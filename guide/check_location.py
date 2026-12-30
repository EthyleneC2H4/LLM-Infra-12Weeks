"""在独立浏览器里验证移动目录、Windows 文件地址以及网页子目录，不读写系统剪贴板。"""

import os
import shlex
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import Page, expect

BOOK = Path(__file__).resolve().parents[1] / "index.html"


def copied(page: Page, selector: str) -> str:
    page.locator(selector).first.click()
    field = page.locator("#manual-copy")
    expect(field).to_be_visible()
    value = field.input_value()
    page.keyboard.press("Escape")
    return value


def check_relocated(page: Page):
    page.add_init_script('Object.defineProperty(navigator, "clipboard", {value: undefined})')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "新课程 #2 100% & 'lab'"
        root.mkdir()
        guide = root / "index.html"
        guide.write_bytes(BOOK.read_bytes())
        page.goto(guide.as_uri() + "#w01-A")
        command = copied(page, "#begin .with-path")
        if os.name == "nt":
            assert str(root).replace("'", "''") in command
            assert "python labs/run.py 01" in command
        else:
            directory, run = command.split(" &&\n")
            assert Path(shlex.split(directory)[1]) == root
            assert run == "python3 labs/run.py 01"
        page.locator("#begin [data-root]").click()
        assert Path(page.locator("#workspace-path").inner_text()) == root
        page.keyboard.press("Escape")
        page.locator("#w01-starter").click()
        path = root / "labs/my_lab.py"
        assert copied(page, "#workspace [data-copy-path]") == str(path)
        for scheme in ("vscode", "cursor"):
            href = page.locator(f'#workspace [data-editor="{scheme}"]').get_attribute("href")
            link = urlsplit(href)
            assert (link.scheme, link.netloc, link.fragment) == (scheme, "file", "")
            assert unquote(link.path) == unquote(urlsplit(path.as_uri()).path) + ":10"
        page.keyboard.press("Escape")
        page.goto(guide.as_uri() + "#labs-start")
        block = page.locator("#labs .cmd").first
        expect(block.locator(".with-path")).to_be_visible()
        assert (
            block.locator("code").inner_text().strip().startswith(("python3 -c", "python -c"))
        )


def check_served(page: Page):
    # Simulate a static web server in a subdirectory. No files leave this machine.
    page.add_init_script('Object.defineProperty(navigator, "clipboard", {value: undefined})')
    url = "https://course.invalid/a/b/index.html"
    page.route(
        url, lambda route: route.fulfill(path=BOOK, content_type="text/html; charset=utf-8")
    )
    page.goto(url + "#w01-A")
    expect(page.locator("#begin .with-path")).to_have_count(0)
    expect(page.locator("#begin")).not_to_contain_text("复制含路径命令")
    assert copied(page, "#begin .copy") == "python3 labs/run.py 01"
    page.locator("#begin [data-root]").click()
    expect(page.locator("#workspace-path")).to_have_text("./")
    expect(page.locator("#working-directory")).to_be_hidden()
    page.keyboard.press("Escape")
    page.locator("#w01-starter").click()
    assert copied(page, "#workspace [data-copy-path]") == "labs/my_lab.py"
    expect(page.locator("#workspace [data-editor]:visible")).to_have_count(0)
    page.keyboard.press("Escape")
    page.locator('#begin [data-file="labs/training.py"]').click()
    expect(page.locator("#previewbody mark")).to_contain_text("def w01(")
    assert copied(page, "#preview [data-copy-path]") == "labs/training.py"
    expect(page.locator("#preview [data-editor]:visible")).to_have_count(0)


def check_windows_url(page: Page):
    # Exercise the Windows URL branch even on a POSIX test machine.
    page.add_init_script('Object.defineProperty(navigator, "clipboard", {value: undefined})')
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "index.html"
        markup = BOOK.read_text(encoding="utf-8")
        base = "file:///D:/Courses/My%20LLM%20%23%20O%27Neil/"
        target.write_text(
            markup.replace("<head>", f'<head><base href="{base}">', 1), encoding="utf-8"
        )
        page.goto(target.as_uri() + "#w01-A")
        page.locator("#begin [data-root]").click()
        assert (
            page.locator("#workspace-path").inner_text().rstrip("\\")
            == r"D:\Courses\My LLM # O'Neil"
        )
        page.keyboard.press("Escape")
        command = copied(page, "#begin .with-path")
        assert r"Set-Location -LiteralPath 'D:\Courses\My LLM # O''Neil" in command
        assert "python labs/run.py 01" in command
        assert "&&" not in command
        page.locator("#w01-starter").click()
        assert (
            copied(page, "#workspace [data-copy-path]")
            == r"D:\Courses\My LLM # O'Neil\labs\my_lab.py"
        )
        editor = page.locator('#workspace [data-editor="vscode"]').get_attribute("href")
        assert unquote(urlsplit(editor).path) == "/D:/Courses/My LLM # O'Neil/labs/my_lab.py:10"
        page.keyboard.press("Escape")
        page.goto(target.as_uri() + "#qwen-ready")
        local = copied(page, "#qwen-ready + .cmd .with-path")
        assert r".\.qwen-venv\Scripts\python.exe labs/qwen_lab.py infer" in local
        page.goto(target.as_uri() + "#ascend-measure")
        page.locator('[data-asc-unit="measure"] details').last.locator("summary").click()
        command = copied(page,'[data-asc-unit="measure"] .cmd:has-text("ascend_bench.py") .with-path')
        assert r".\.qwen-venv\Scripts\python.exe labs/ascend_bench.py" in command
        assert r"--evalscope .\.venv-eval\Scripts\evalscope.exe" in command
        page.goto(target.as_uri() + "#ascend-hardware")
        expect(page.locator("#as-machine .with-path")).to_have_count(0)
        page.goto(target.as_uri() + "#qwen-cloud")
        remote = page.locator("#qwen .cmd").filter(has_text="download.pytorch.org/whl/cu128")
        expect(remote.locator(".with-path")).to_have_count(0)
        expect(remote.locator("code")).to_contain_text(".qwen-venv/bin/python")
