# repo-reader

One HTML file for a whole repository. Open it offline.

```bash
pip install repo-reader
repo-reader https://github.com/pallets/click -o click.html
```

A local checkout works the same way: `repo-reader ./click -o click.html`.

![Overview of the Click repository](docs/overview.png)

The overview is a treemap of packages. Open one to get file cards, then a file. Each Python file can carry a diagram of how its classes are built, how they inherit, or which functions call which. Click a block and the source scrolls to that line.

![ClickException hierarchy in exceptions.py](docs/file.png)

![Walking from the overview into a file, a diagram, search, and the import graph](docs/demo.gif)

`/` focuses search. Arrow keys or `[` `]` move between files. `Esc` goes back. The tree on the left filters as you type. Focus mode zooms the diagram (`+`, `-`, fit, `0`).

## Diagrams

Python is read with `ast`. For a class, attributes assigned in `__init__` and used in `forward` (or `__call__`, or the method that touches `self` the most) become a data-flow diagram. If nothing consumes them, they stay as a composition chain. Bases become a hierarchy. Calls inside the file become a call graph. Other languages are listed and searched; headings and leading comments are picked up, but they do not get structural diagrams. Register another analyzer on `repo_reader.analyze.register` if you want one.

The drawing is a small seeded wobble, in the spirit of [rough.js](https://github.com/rough-stuff/rough) (MIT). It is not a copy of that library. Kalam is embedded under the SIL Open Font License (`src/repo_reader/fonts/OFL.txt`).

## Flags

```text
repo-reader <github-url | owner/repo | path> -o reader.html
    --ref REF          branch, tag, or commit
    --depth N          clone depth (1 by default, 0 for full history)
    --include GLOB     repeatable
    --exclude GLOB     repeatable
    --theme dark|light
    --max-files N      default 2000
```

`--llm` asks an OpenAI-compatible chat API for a one-line summary per Python file (capped at 40). Set `REPO_READER_LLM_API_KEY` or `OPENAI_API_KEY`, and optionally `REPO_READER_LLM_BASE_URL` and `REPO_READER_LLM_MODEL`. With no key the flag is skipped and the page is still written.

## MCP

```bash
pip install "repo-reader[mcp]"
repo-reader-mcp
```

The server exposes `build_reader(repo_url, ref="")` and returns the path of `reader.html` in the working directory.

## Library

```python
from repo_reader import build_reader

build_reader("pallets/click", "click.html", ref="main", theme="dark")
```

## Limits

The analyzer sees what is written down. `setattr`, `eval`, factories, and calls through a variable are missed. Cross-file call graphs are not drawn; imports are. Repositories stop at 2000 files unless you raise `--max-files`, and the HTML grows with the source it embeds. Generated pages for large trees are big.
