from pathlib import Path

import pytest

from repo_reader.build import build_reader

FIXTURE = Path(__file__).parent / "fixtures" / "tinyrepo"


def test_reader_navigation(tmp_path):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright

    out = tmp_path / "reader.html"
    build_reader(str(FIXTURE), out)
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(out.as_uri())
        page.wait_for_selector("#tm .tmc")
        page.locator("#tm .tmc", has_text="tiny").click()
        page.wait_for_selector(".fcard", state="visible")
        page.locator("#mf").fill("model")
        page.locator(".fcard", has_text="models.py").click()
        page.wait_for_selector("#code .L")
        page.locator("svg.diagram g.node", has_text="norm").first.click()
        page.wait_for_selector("#code .L.hl")
        highlighted = page.locator("#code .L.hl").inner_text()
        assert "norm" in highlighted

        page.locator(".fbtn").first.click()
        page.wait_for_selector("#fov.on")
        page.locator("#fov button[data-a=in]").click()
        zoom = page.locator("#fov .fz").inner_text()
        assert zoom.endswith("%")
        assert zoom != "100%"
        page.locator("#fov g.node[data-line]").first.click()
        page.wait_for_selector("#fov.on", state="hidden")
        page.wait_for_selector("#code .L.hl")

        page.keyboard.press("]")
        page.wait_for_function(
            "() => (document.querySelector('.crumbs b') || {}).textContent.includes('pipeline.py')"
        )
        page.keyboard.press("[")
        page.wait_for_function(
            "() => (document.querySelector('.crumbs b') || {}).textContent.includes('models.py')"
        )
        page.keyboard.press("Escape")
        page.wait_for_selector("#center .fcard")
        page.keyboard.press("Escape")
        page.wait_for_selector("#tm .tmc")

        page.locator("#q").fill("finalize")
        page.wait_for_selector("#sr .hit")
        page.locator("#sr .hit", has_text="finalize").first.click()
        page.wait_for_selector("#code")
        assert "helpers.py" in page.locator(".crumbs").inner_text()

        page.locator("nav button", has_text="Imports").click()
        page.wait_for_selector("#graph svg g.node")
        assert page.locator("#graph svg g.node").count() >= 3
        page.locator("#graph svg g.node", has_text="pipeline.py").click()
        page.wait_for_selector("#ginfo .li")
        browser.close()
    assert errors == []
