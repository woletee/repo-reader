from repo_reader.analyze.python import PythonAnalyzer
from repo_reader.diagram.build import diagrams_for
from repo_reader.diagram.rough import rough_rect
from repo_reader.diagram.svg import render_svg

PY = PythonAnalyzer()


def test_rough_path_wobbles():
    path = rough_rect(10, 10, 120, 48, seed=7)
    assert "Q" in path
    assert "M" in path
    again = rough_rect(10, 10, 120, 48, seed=7)
    other = rough_rect(10, 10, 120, 48, seed=8)
    assert path == again
    assert path != other


def test_rendered_nodes_are_clickable():
    source = (Path_models())
    record = PY.analyze("tiny/models.py", source)
    record.diagrams = diagrams_for(record)
    encoder = next(diagram for diagram in record.diagrams if diagram.title == "Encoder")
    assert encoder.svg
    assert "data-line=" in encoder.svg
    assert ">norm<" in encoder.svg
    assert ">Norm<" in encoder.svg
    assert 'class="stroke"' in encoder.svg
    hierarchy = next(diagram for diagram in record.diagrams if diagram.kind == "hierarchy")
    assert ">Encoder<" in hierarchy.svg
    assert ">Module<" in hierarchy.svg
    calls = next(diagram for diagram in diagrams_for(PY.analyze("h.py", open_helpers())) if diagram.kind == "calls")
    assert ">normalize<" in calls.svg
    svg = render_svg(encoder)
    assert svg.startswith("<svg")
    assert "var(--" not in svg or "class=" in svg


def Path_models():
    from pathlib import Path

    return (Path(__file__).parent / "fixtures" / "tinyrepo" / "tiny" / "models.py").read_text(encoding="utf-8")


def open_helpers():
    from pathlib import Path

    return (Path(__file__).parent / "fixtures" / "tinyrepo" / "tiny" / "helpers.py").read_text(encoding="utf-8")
