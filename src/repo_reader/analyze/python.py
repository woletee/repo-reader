"""Python structure via the standard library ``ast`` module."""

from __future__ import annotations

import ast

from repo_reader.diagram.flow import class_flows
from repo_reader.model import CallSite, FileRecord, ImportRef, Symbol


def _loc(source: str) -> int:
    return sum(1 for line in source.splitlines() if line.strip())


def _doc(node: ast.AST) -> str:
    text = ast.get_docstring(node) or ""
    text = text.strip()
    return text[:800]


def _unparse(node: ast.AST) -> str:
    try:
        text = ast.unparse(node)
    except (ValueError, TypeError):
        return "..."
    return text if len(text) <= 28 else text[:25] + "..."


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = node.args
    parts: list[str] = []
    positional = list(args.posonlyargs) + list(args.args)
    defaults = list(args.defaults)
    first_default = len(positional) - len(defaults)
    for index, arg in enumerate(positional):
        if index == 0 and arg.arg in {"self", "cls"}:
            if args.posonlyargs and arg is args.posonlyargs[-1]:
                parts.append("/")
            continue
        if index >= first_default:
            parts.append(f"{arg.arg}={_unparse(defaults[index - first_default])}")
        else:
            parts.append(arg.arg)
        if args.posonlyargs and arg is args.posonlyargs[-1]:
            parts.append("/")
    if args.vararg:
        parts.append("*" + args.vararg.arg)
    elif args.kwonlyargs:
        parts.append("*")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        if default is None:
            parts.append(arg.arg)
        else:
            parts.append(f"{arg.arg}={_unparse(default)}")
    if args.kwarg:
        parts.append("**" + args.kwarg.arg)
    text = ", ".join(parts)
    return text if len(text) <= 96 else text[:93] + "..."


def _base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        left = _base_name(node.value) if not isinstance(node.value, ast.Name) else node.value.id
        if isinstance(node.value, ast.Name):
            left = node.value.id
        else:
            left = _base_name(node.value)
        return f"{left}.{node.attr}" if left else node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return ""


def _bases(node: ast.ClassDef) -> list[str]:
    names = []
    for base in node.bases:
        name = _base_name(base)
        if name and name != "object":
            names.append(name)
    return names


class _Calls(ast.NodeVisitor):
    def __init__(self, functions: set[str], methods: dict[str, set[str]]) -> None:
        self.functions = functions
        self.methods = methods
        self.class_stack: list[str] = []
        self.stack: list[str] = []
        self.calls: list[CallSite] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.class_stack.append(node.name)
        self.generic_visit(node)
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if self.class_stack:
            caller = f"{self.class_stack[-1]}.{node.name}"
            known = node.name in self.methods.get(self.class_stack[-1], set())
        else:
            caller = node.name
            known = caller in self.functions
        if not known:
            return
        self.stack.append(caller)
        self.generic_visit(node)
        self.stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_Call(self, node: ast.Call) -> None:
        if self.stack:
            callee = self._callee(node.func)
            if callee and callee != self.stack[-1]:
                self.calls.append(CallSite(self.stack[-1], callee, node.lineno))
        self.generic_visit(node)

    def _callee(self, func: ast.AST) -> str | None:
        if isinstance(func, ast.Name):
            if func.id.startswith("__"):
                return None
            if func.id in self.functions or func.id in self.methods:
                return func.id
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "self"
            and self.class_stack
            and not func.attr.startswith("__")
        ):
            owner = self.class_stack[-1]
            if func.attr in self.methods.get(owner, set()):
                return f"{owner}.{func.attr}"
        return None


class PythonAnalyzer:
    """Extract symbols, imports, calls, and class data-flow from Python source."""

    extensions = (".py", ".pyi")
    language = "python"

    def analyze(self, path: str, source: str) -> FileRecord:
        record = FileRecord(path=path, language="python", loc=_loc(source), source=source)
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError) as exc:
            record.parse_error = exc.__class__.__name__ + (f": {exc.msg}" if getattr(exc, "msg", "") else "")
            return record
        record.docstring = _doc(tree)
        functions: set[str] = set()
        methods: dict[str, set[str]] = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.add(node.name)
                record.symbols.append(
                    Symbol(
                        name=node.name,
                        kind="function",
                        lineno=node.lineno,
                        end_lineno=node.end_lineno or node.lineno,
                        signature=_signature(node),
                        docstring=_doc(node),
                    )
                )
            elif isinstance(node, ast.ClassDef):
                methods[node.name] = set()
                record.symbols.append(
                    Symbol(
                        name=node.name,
                        kind="class",
                        lineno=node.lineno,
                        end_lineno=node.end_lineno or node.lineno,
                        docstring=_doc(node),
                        bases=_bases(node),
                    )
                )
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods[node.name].add(child.name)
                        record.symbols.append(
                            Symbol(
                                name=child.name,
                                kind="method",
                                lineno=child.lineno,
                                end_lineno=child.end_lineno or child.lineno,
                                signature=_signature(child),
                                docstring=_doc(child),
                                parent=node.name,
                            )
                        )
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    record.imports.append(ImportRef(alias.name, [], node.lineno, 0))
            elif isinstance(node, ast.ImportFrom):
                record.imports.append(
                    ImportRef(
                        node.module or "",
                        [alias.name for alias in node.names],
                        node.lineno,
                        node.level or 0,
                    )
                )
        # Imports nested in functions still matter for the graph.
        if not any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body):
            pass
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and node not in tree.body:
                for alias in node.names:
                    record.imports.append(ImportRef(alias.name, [], getattr(node, "lineno", 0), 0))
            elif isinstance(node, ast.ImportFrom) and node not in tree.body:
                record.imports.append(
                    ImportRef(
                        node.module or "",
                        [alias.name for alias in node.names],
                        getattr(node, "lineno", 0),
                        node.level or 0,
                    )
                )
        visitor = _Calls(functions, methods)
        visitor.visit(tree)
        record.calls = visitor.calls
        record.flows = class_flows(tree)
        return record
