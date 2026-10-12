from pathlib import Path

from repo_reader.analyze.python import PythonAnalyzer
from repo_reader.analyze.registry import for_path, register, unregister
from repo_reader.model import RepoMeta, Symbol
from repo_reader.scan import compile_glob, group_packages, index_repository

FIXTURE = Path(__file__).parent / "fixtures" / "tinyrepo"
PY = PythonAnalyzer()


def _file(index, path):
    return next(record for record in index.files if record.path == path)


def test_dataflow_hierarchy_and_calls():
    index = index_repository(FIXTURE, RepoMeta(name="tinyrepo"))
    models = _file(index, "tiny/models.py")
    encoder = next(symbol for symbol in models.symbols if symbol.name == "Encoder")
    assert encoder.bases == ["Block"]
    block = next(symbol for symbol in models.symbols if symbol.name == "Block")
    assert block.bases == ["nn.Module"]

    flow = next(diagram for diagram in models.flows if diagram.title == "Encoder")
    assert flow.kind == "flow"
    assert flow.caption == "forward"
    labels = {node.label: node for node in flow.nodes}
    assert {"norm", "proj", "down", "x"} <= labels.keys()
    assert labels["norm"].sublabel == "Norm"
    assert labels["down"].sublabel == "Downsample"
    source_lines = models.source.splitlines()
    for node in flow.nodes:
        if node.kind == "op":
            assert node.label in source_lines[node.lineno - 1]

    stack = next(diagram for diagram in models.flows if diagram.title == "Stack")
    assert stack.kind == "composition"
    assert [node.label for node in stack.nodes] == ["first", "second"]
    assert stack.nodes[0].sublabel == "Norm"

    helpers = _file(index, "tiny/helpers.py")
    edges = {(site.caller, site.callee) for site in helpers.calls}
    assert ("normalize", "_clean") in edges
    assert ("finalize", "_wrap") in edges
    assert ("finalize", "_clean") in edges

    pipeline = _file(index, "tiny/pipeline.py")
    assert ("run", "prepare") in {(site.caller, site.callee) for site in pipeline.calls}
    imported = {imp.module: imp for imp in pipeline.imports}
    assert imported["tiny.models"].internal
    assert imported["tiny.models"].target == "tiny/models.py"
    assert imported["tiny.helpers"].target == "tiny/helpers.py"
    assert "tiny/pipeline.py" in [path for path in _importers(index, "tiny/models.py")]

    init = _file(index, "tiny/__init__.py")
    assert init.imports[0].internal
    assert init.imports[0].target == "tiny/models.py"

    names = {package.name for package in index.packages}
    assert "tiny" in names
    assert "root" in names


def _importers(index, path):
    found = []
    for record in index.files:
        for imp in record.imports:
            targets = {imp.target} | {item[1] for item in imp.name_targets}
            if path in targets:
                found.append(record.path)
    return found


def test_fork_joins_and_syntax_error():
    source = "class Fork:\n    def __init__(self):\n        self.left = Left()\n        self.right = Right()\n        self.out = Out()\n    def forward(self, x):\n        a = self.left(x)\n        b = self.right(x)\n        return self.out(a, b)\n"
    record = PY.analyze("fork.py", source)
    flow = record.flows[0]
    from repo_reader.diagram.svg import layout

    placed, _w, _h = layout(flow)
    ids = {node.label: node.id for node in flow.nodes}
    assert placed[ids["left"]][1] == placed[ids["right"]][1]
    assert placed[ids["out"]][1] > placed[ids["left"]][1]

    broken = PY.analyze("bad.py", "def (\n")
    assert broken.parse_error
    assert broken.symbols == []
    assert "def" in broken.source


def test_globs_and_grouping():
    assert compile_glob("*.py").search("pkg/mod.py")
    assert compile_glob("*.py").search("mod.py")
    assert not compile_glob("*.py").search("mod.pyi.txt")
    assert compile_glob("tiny/*.py").search("tiny/models.py")
    assert not compile_glob("tiny/*.py").search("tiny/sub/models.py")
    assert compile_glob("**/node_modules/**").search("node_modules/leftpad/index.js")
    assert compile_glob("**/node_modules/**").search("web/node_modules/leftpad/index.js")
    assert compile_glob("tests/**").search("tests/test_a.py")
    assert compile_glob(".git/**").search(".git/config")
    groups = group_packages(["README.md", "tiny/a.py", "tiny/b.py"])
    assert {group.name for group in groups} == {"root", "tiny"}
    src_layout = group_packages(
        [
            "src/click/core.py",
            "src/click/decorators.py",
            "docs/index.rst",
            "tests/test_core.py",
            "README.md",
        ]
    )
    assert "click" in {group.name for group in src_layout}
    click = next(group for group in src_layout if group.name == "click")
    assert "src/click/core.py" in click.files


def test_register_language(tmp_path):
    from repo_reader.analyze.generic import GenericAnalyzer

    class Foo:
        extensions = (".foo",)
        language = "foo"

        def analyze(self, path, source):
            record = GenericAnalyzer().analyze(path, source)
            record.language = "foo"
            record.symbols.append(Symbol("marker", "function", 1))
            return record

    analyzer = register(Foo())
    try:
        assert for_path("x.foo") is analyzer
        root = tmp_path / "repo"
        root.mkdir()
        (root / "note.foo").write_text("hello from foo\n", encoding="utf-8")
        index = index_repository(root, RepoMeta(name="repo"), include=["*.foo"])
    finally:
        unregister(analyzer)
    assert len(index.files) == 1
    assert index.files[0].language == "foo"
    assert index.files[0].symbols[0].name == "marker"


def test_include_exclude_and_cap(tmp_path):
    root = tmp_path / "repo"
    (root / "pkg").mkdir(parents=True)
    (root / "pkg" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "pkg" / "b.py").write_text("y = 2\n", encoding="utf-8")
    (root / "skip.md").write_text("# no\n", encoding="utf-8")
    only = index_repository(root, RepoMeta(name="repo"), include=["*.py"])
    assert {record.path for record in only.files} == {"pkg/a.py", "pkg/b.py"}
    skipped = index_repository(root, RepoMeta(name="repo"), exclude=["pkg/**"])
    assert all(not record.path.startswith("pkg/") for record in skipped.files)
    capped = index_repository(root, RepoMeta(name="repo"), max_files=1)
    assert len(capped.files) == 1
    assert capped.meta.omitted == 2
