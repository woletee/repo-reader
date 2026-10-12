import base64
import gzip
import json
import re
from pathlib import Path

from repo_reader.build import build_reader
from repo_reader.enrich import ChatCompletionsSummarizer
from repo_reader.fetch import parse_github
from repo_reader.model import RepoMeta
from repo_reader.scan import index_repository

FIXTURE = Path(__file__).parent / "fixtures" / "tinyrepo"


def _html(tmp_path, **kwargs):
    out = tmp_path / "reader.html"
    build_reader(str(FIXTURE), out, **kwargs)
    return out.read_text(encoding="utf-8")


def test_offline_roundtrip(tmp_path):
    html = _html(tmp_path)
    assert 'data-theme="dark"' in html
    assert "data:font/woff;base64," in html
    assert "fonts.googleapis" not in html
    assert "cdn." not in html
    assert "Kalam" not in html or "font-family:'Hand'" in html
    payload = json.loads(re.search(r'id="payload"[^>]*>(.*?)</script>', html, re.S).group(1))
    models = next(item for item in payload["files"] if item["path"] == "tiny/models.py")
    assert any("norm" in diagram["svg"] and "data-line=" in diagram["svg"] for diagram in models["diagrams"])
    assert any(package["name"] == "tiny" for package in payload["packages"])
    blob = re.search(r'id="srcb64"[^>]*>(.*?)</script>', html, re.S).group(1)
    sources = json.loads(gzip.decompress(base64.b64decode(blob)))
    assert "class Encoder" in sources["tiny/models.py"]
    assert "def finalize" in sources["tiny/helpers.py"]


def test_light_theme(tmp_path):
    html = _html(tmp_path, theme="light")
    assert 'data-theme="light"' in html


def test_github_parse_and_missing_source(tmp_path):
    assert parse_github("https://github.com/pallets/click") == ("pallets", "click")
    assert parse_github("https://github.com/pallets/click.git") == ("pallets", "click")
    assert parse_github("git@github.com:pallets/click.git") == ("pallets", "click")
    assert parse_github("pallets/click") == ("pallets", "click")
    assert parse_github("https://example.com/nope") is None
    try:
        build_reader(str(tmp_path / "missing"), tmp_path / "out.html")
        raise AssertionError("expected SystemExit")
    except SystemExit as exc:
        assert "Not a local directory" in str(exc)


def test_chat_summarizer(monkeypatch):
    captured = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "Loads models.\nextra"}}]}).encode()

    def fake_urlopen(request, timeout=30):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode())
        captured["auth"] = request.get_header("Authorization")
        return Resp()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    summarizer = ChatCompletionsSummarizer("https://llm.example/v1", "secret", "demo-model")
    text = summarizer.summarize(path="a.py", language="python", docstring="hi", outline="class A", excerpt="x")
    assert text == "Loads models."
    assert captured["url"] == "https://llm.example/v1/chat/completions"
    assert captured["body"]["model"] == "demo-model"
    assert captured["auth"] == "Bearer secret"

    index = index_repository(FIXTURE, RepoMeta(name="tinyrepo"))
    from repo_reader.enrich import apply_summaries

    class Fixed:
        def summarize(self, **kwargs):
            return "A short note." if kwargs["path"].endswith("models.py") else None

    assert apply_summaries(index.files, Fixed()) >= 1
    models = next(record for record in index.files if record.path == "tiny/models.py")
    assert models.summary == "A short note."
