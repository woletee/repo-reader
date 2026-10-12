from pathlib import Path

from repo_reader.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "tinyrepo"


def test_cli_writes_html(tmp_path):
    out = tmp_path / "out" / "reader.html"
    code = main([str(FIXTURE), "-o", str(out), "--theme", "light", "--include", "*.py", "--exclude", "**/helpers.py"])
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert 'data-theme="light"' in text
    assert "tiny/helpers.py" not in text
    assert "tiny/models.py" in text


def test_cli_llm_without_key(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("REPO_READER_LLM_API_KEY", raising=False)
    out = tmp_path / "reader.html"
    code = main([str(FIXTURE), "-o", str(out), "--llm"])
    assert code == 0
    assert "class Encoder" in out.read_text(encoding="utf-8") or "Encoder" in out.read_text(encoding="utf-8")


def test_mcp_tool_writes_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from repo_reader.mcp_server import build_reader

    path = build_reader(str(FIXTURE), "")
    assert Path(path).is_file()
    assert Path(path).name == "reader.html"


def test_mcp_server_registers():
    import asyncio

    pytest = __import__("pytest")
    pytest.importorskip("mcp")
    from repo_reader.mcp_server import make_server

    server = make_server()
    tools = server.list_tools()
    if asyncio.iscoroutine(tools):
        tools = asyncio.run(tools)
    assert "build_reader" in [tool.name for tool in tools]
