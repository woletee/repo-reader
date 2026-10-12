"""Data-flow and composition diagrams from a Python AST.

``nn.Module`` style is the motivating case: names assigned to constructors in
``__init__`` and used in ``forward`` become a diagram. The same pass works for
any class that builds attributes and calls them.
"""

from __future__ import annotations

import ast

from repo_reader.model import Diagram, DiagramEdge, DiagramNode

_SKIP_CALLS = {
    "super",
    "print",
    "len",
    "range",
    "enumerate",
    "zip",
    "map",
    "filter",
    "isinstance",
    "issubclass",
    "type",
    "int",
    "str",
    "float",
    "bool",
    "list",
    "dict",
    "set",
    "tuple",
    "min",
    "max",
    "sum",
    "abs",
    "any",
    "all",
    "sorted",
    "reversed",
    "repr",
    "hash",
    "id",
    "open",
    "getattr",
    "setattr",
    "hasattr",
}


def _dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""


def _short_type(name: str) -> str:
    if not name or name in _SKIP_CALLS:
        return ""
    parts = [part for part in name.split(".") if part and part not in {"self"}]
    if not parts:
        return ""
    if parts[0] in _SKIP_CALLS and len(parts) == 1:
        return ""
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return parts[-1]


def _ctor_label(node: ast.AST) -> str:
    if isinstance(node, ast.Call):
        return _short_type(_dotted(node.func))
    if isinstance(node, ast.IfExp):
        return _ctor_label(node.body) or _ctor_label(node.orelse)
    if isinstance(node, ast.BoolOp):
        for value in node.values:
            label = _ctor_label(value)
            if label:
                return label
    return ""


def _self_attr(target: ast.AST) -> str | None:
    if (
        isinstance(target, ast.Attribute)
        and isinstance(target.value, ast.Name)
        and target.value.id == "self"
        and isinstance(target.ctx, ast.Store)
    ):
        return target.attr
    return None


class _Attr:
    def __init__(self, name: str, callee: str, lineno: int) -> None:
        self.name = name
        self.callee = callee
        self.lineno = lineno


def _init_attrs(cls: ast.ClassDef) -> dict[str, _Attr]:
    attrs: dict[str, _Attr] = {}
    for node in cls.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "__init__":
            _scan_init(node, attrs)
    return attrs


def _scan_init(fn: ast.AST, attrs: dict[str, _Attr]) -> None:
    for stmt in getattr(fn, "body", []):
        if isinstance(stmt, ast.Assign):
            label = _ctor_label(stmt.value)
            if not label:
                continue
            for target in stmt.targets:
                name = _self_attr(target)
                if name:
                    attrs[name] = _Attr(name, label, stmt.lineno)
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            label = _ctor_label(stmt.value)
            name = _self_attr(stmt.target)
            if label and name:
                attrs[name] = _Attr(name, label, stmt.lineno)
        elif isinstance(stmt, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
            _scan_init(stmt, attrs)
            for handler in getattr(stmt, "handlers", []):
                _scan_init(handler, attrs)
            orelse = getattr(stmt, "orelse", None)
            if orelse:
                _scan_init(ast.Module(body=orelse, type_ignores=[]), attrs)
            final = getattr(stmt, "finalbody", None)
            if final:
                _scan_init(ast.Module(body=final, type_ignores=[]), attrs)


def _describe_call(node: ast.Call, attrs: dict[str, _Attr], local_names: set[str]) -> tuple[str, str, str] | None:
    func = node.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "self":
        if func.attr.startswith("__"):
            return None
        info = attrs.get(func.attr)
        return func.attr, info.callee if info else "", "op"
    if isinstance(func, ast.Name) and func.id in local_names and func.id not in _SKIP_CALLS:
        return func.id, "", "call"
    return None


class _Flow:
    def __init__(self, attrs: dict[str, _Attr], local_names: set[str]) -> None:
        self.attrs = attrs
        self.local_names = local_names
        self.nodes: list[DiagramNode] = []
        self.edges: list[DiagramEdge] = []
        self.env: dict[str, list[str]] = {}
        self._n = 0

    def _id(self) -> str:
        self._n += 1
        return f"n{self._n}"

    def _add(self, label: str, sub: str, lineno: int, kind: str, deps: list[str]) -> str:
        ident = self._id()
        seen: set[str] = set()
        clean: list[str] = []
        for dep in deps:
            if dep and dep not in seen and dep != ident:
                seen.add(dep)
                clean.append(dep)
        self.nodes.append(DiagramNode(ident, label, sub, lineno, kind))
        for dep in clean:
            self.edges.append(DiagramEdge(dep, ident))
        return ident

    def add_input(self, name: str, lineno: int) -> None:
        ident = self._add(name, "", lineno, "input", [])
        self.env[name] = [ident]

    def lift(self, node: ast.AST | None) -> list[str]:
        if node is None:
            return []
        if isinstance(node, ast.Call):
            deps: list[str] = []
            for arg in node.args:
                deps.extend(self.lift(arg))
            for kw in node.keywords:
                if kw.value is not None:
                    deps.extend(self.lift(kw.value))
            described = _describe_call(node, self.attrs, self.local_names)
            if described is None:
                return deps
            label, sub, kind = described
            return [self._add(label, sub, node.lineno, kind, deps)]
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            return list(self.env.get(node.id, []))
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "self" and node.attr in self.attrs:
                info = self.attrs[node.attr]
                return [self._add(node.attr, info.callee, node.lineno, "op", self.lift(node.value))]
            return self.lift(node.value)
        if isinstance(node, ast.NamedExpr):
            ids = self.lift(node.value)
            self.env[node.target.id] = ids
            return ids
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            out: list[str] = []
            for elt in node.elts:
                out.extend(self.lift(elt))
            return out
        if isinstance(node, ast.Dict):
            out = []
            for value in node.values:
                out.extend(self.lift(value))
            return out
        if isinstance(node, ast.BinOp):
            return self.lift(node.left) + self.lift(node.right)
        if isinstance(node, ast.UnaryOp):
            return self.lift(node.operand)
        if isinstance(node, ast.BoolOp):
            out = []
            for value in node.values:
                out.extend(self.lift(value))
            return out
        if isinstance(node, ast.Compare):
            out = self.lift(node.left)
            for comp in node.comparators:
                out.extend(self.lift(comp))
            return out
        if isinstance(node, ast.IfExp):
            return self.lift(node.test) + self.lift(node.body) + self.lift(node.orelse)
        if isinstance(node, ast.Subscript):
            return self.lift(node.value) + self.lift(node.slice)
        if isinstance(node, ast.Starred):
            return self.lift(node.value)
        if isinstance(node, (ast.Await, ast.Yield, ast.YieldFrom)):
            return self.lift(getattr(node, "value", None))
        if isinstance(node, ast.JoinedStr):
            out = []
            for value in node.values:
                if isinstance(value, ast.FormattedValue):
                    out.extend(self.lift(value.value))
            return out
        if isinstance(node, ast.FormattedValue):
            return self.lift(node.value)
        return []

    def stmt(self, statement: ast.stmt) -> None:
        if isinstance(statement, ast.Assign):
            ids = self.lift(statement.value)
            for target in statement.targets:
                self._bind(target, ids)
        elif isinstance(statement, ast.AnnAssign) and statement.value is not None:
            ids = self.lift(statement.value)
            self._bind(statement.target, ids)
        elif isinstance(statement, ast.AugAssign):
            ids = []
            if isinstance(statement.target, ast.Name):
                ids.extend(self.env.get(statement.target.id, []))
            ids.extend(self.lift(statement.value))
            self._bind(statement.target, ids)
        elif isinstance(statement, ast.Return) and statement.value is not None:
            self.lift(statement.value)
        elif isinstance(statement, ast.Expr):
            self.lift(statement.value)
        elif isinstance(statement, ast.If):
            self.lift(statement.test)
            for child in statement.body + statement.orelse:
                self.stmt(child)
        elif isinstance(statement, ast.For):
            self.lift(statement.iter)
            if isinstance(statement.target, ast.Name):
                self.env.setdefault(statement.target.id, [])
            for child in statement.body + statement.orelse:
                self.stmt(child)
        elif isinstance(statement, ast.While):
            self.lift(statement.test)
            for child in statement.body + statement.orelse:
                self.stmt(child)
        elif isinstance(statement, (ast.With, ast.AsyncWith)):
            for item in statement.items:
                ids = self.lift(item.context_expr)
                if isinstance(item.optional_vars, ast.Name):
                    self.env[item.optional_vars.id] = ids
            for child in statement.body:
                self.stmt(child)
        elif isinstance(statement, ast.Try):
            for child in statement.body + statement.orelse + statement.finalbody:
                self.stmt(child)
            for handler in statement.handlers:
                for child in handler.body:
                    self.stmt(child)
        elif isinstance(statement, (ast.AsyncFor,)):
            self.lift(statement.iter)
            for child in statement.body:
                self.stmt(child)

    def _bind(self, target: ast.AST, ids: list[str]) -> None:
        if isinstance(target, ast.Name):
            self.env[target.id] = ids
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self._bind(elt, ids)


def _prune(nodes: list[DiagramNode], edges: list[DiagramEdge]) -> tuple[list[DiagramNode], list[DiagramEdge]]:
    used = {edge.src for edge in edges} | {edge.dst for edge in edges}
    kept = [node for node in nodes if node.id in used]
    ids = {node.id for node in kept}
    kept_edges = [edge for edge in edges if edge.src in ids and edge.dst in ids]
    return kept, kept_edges


def _params(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    names = [arg.arg for arg in fn.args.args]
    if names and names[0] == "self":
        names = names[1:]
    names += [arg.arg for arg in fn.args.kwonlyargs]
    if fn.args.vararg:
        names.append(fn.args.vararg.arg)
    return names


def _self_call_count(fn: ast.AST) -> int:
    count = 0
    for node in ast.walk(fn):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "self"
            and not node.func.attr.startswith("__")
        ):
            count += 1
    return count


def _pick_method(cls: ast.ClassDef) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    methods = [node for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    by_name = {node.name: node for node in methods}
    if "forward" in by_name:
        return by_name["forward"]
    if "__call__" in by_name:
        return by_name["__call__"]
    best: ast.FunctionDef | ast.AsyncFunctionDef | None = None
    best_n = 1
    for method in methods:
        if method.name.startswith("__"):
            continue
        count = _self_call_count(method)
        if count > best_n:
            best, best_n = method, count
    return best


def _composition(cls: ast.ClassDef, attrs: dict[str, _Attr]) -> Diagram | None:
    ordered = sorted(attrs.values(), key=lambda item: (item.lineno, item.name))
    if len(ordered) < 2:
        return None
    nodes: list[DiagramNode] = []
    edges: list[DiagramEdge] = []
    previous: str | None = None
    for index, attr in enumerate(ordered):
        ident = f"a{index}"
        nodes.append(DiagramNode(ident, attr.name, attr.callee, attr.lineno, "op"))
        if previous:
            edges.append(DiagramEdge(previous, ident, "flow"))
        previous = ident
    return Diagram(
        title=cls.name,
        kind="composition",
        lineno=cls.lineno,
        caption="built in __init__",
        nodes=nodes,
        edges=edges,
    )


def _flow_for(
    cls: ast.ClassDef,
    method: ast.FunctionDef | ast.AsyncFunctionDef,
    attrs: dict[str, _Attr],
    local_names: set[str],
) -> Diagram | None:
    flow = _Flow(attrs, local_names)
    for name in _params(method):
        flow.add_input(name, method.lineno)
    for statement in method.body:
        flow.stmt(statement)
    nodes, edges = _prune(flow.nodes, flow.edges)
    if len(edges) < 1 or len([node for node in nodes if node.kind != "input"]) < 1:
        return None
    # A single call with only its input is too thin to draw.
    ops = [node for node in nodes if node.kind != "input"]
    if len(ops) < 2 and len(attrs) < 2:
        return None
    if len(ops) < 1:
        return None
    if len(nodes) > 22:
        keep = {node.id for node in nodes[:22]}
        nodes = [node for node in nodes if node.id in keep]
        edges = [edge for edge in edges if edge.src in keep and edge.dst in keep]
    return Diagram(
        title=cls.name,
        kind="flow",
        lineno=cls.lineno,
        caption=method.name,
        nodes=nodes,
        edges=edges,
    )


def class_flows(tree: ast.AST) -> list[Diagram]:
    """Diagrams for classes in one parsed module."""
    diagrams: list[Diagram] = []
    local_names: set[str] = set()
    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            local_names.add(node.name)
    for node in getattr(tree, "body", []):
        if not isinstance(node, ast.ClassDef):
            continue
        attrs = _init_attrs(node)
        method = _pick_method(node)
        diagram = _flow_for(node, method, attrs, local_names) if method else None
        if diagram is None:
            diagram = _composition(node, attrs)
        if diagram is not None:
            diagrams.append(diagram)
    return diagrams
