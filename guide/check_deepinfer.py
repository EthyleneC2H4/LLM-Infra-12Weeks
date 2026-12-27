"""DeepInfer browser checks. Use only throwaway contexts, with remote media blocked."""

import json
import re
from pathlib import Path

from playwright.sync_api import Page, expect

BOOK = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def check_deepinfer(page: Page):
    page.goto(BOOK + "#home")
    link = page.locator('#home a[href="#deepinfer"]').first
    expect(link).to_be_visible()
    link.click()
    expect(page.locator("#deepinfer")).to_be_visible()
    expect(page.locator("#di-count")).to_contain_text("0 / 5")
    for no in range(8, 13):
        week = f"{no:02}"
        page.goto(BOOK + f"#w{week}")
        page.locator(f'[data-hours="w{week}"] [data-budget="8"]').click()
        page.locator(f'#w{week} [data-option="8"]').click()
        unit = page.locator(f'[data-di-unit="{week}"]')
        expect(unit.locator("h2")).to_be_in_viewport()
        unit.locator('[data-file="labs/deepinfer_lab.py"]').click()
        expect(page.locator("#previewbody mark")).to_contain_text("def ")
        page.keyboard.press("Escape")
        unit.locator("[data-write]").click()
        page.locator("#quick-text").fill(f"专题 {week} 实验结论")
        page.keyboard.press("Escape")
        unit.locator("[data-di-check]").check()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    page.reload()
    expect(page.locator("#di-count")).to_contain_text("5 / 5")
    page.goto(BOOK + "#notebook")
    with page.expect_download() as dl:
        page.locator("#notebook .backup").click()
    saved = dl.value.path()
    progress = json.loads(saved.read_text(encoding="utf8"))["progress"]
    assert sum(progress["deepinfer"].values()) == 5
    assert progress["responses"]["w08-deepinfer"] == "专题 08 实验结论"
    with page.expect_download() as dl:
        page.locator("#notebook .export").click()
    md = dl.value.path().read_text(encoding="utf8")
    assert "专题 12 实验结论" in md and "BV1214q6nE1m" in md
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(saved)
    expect(page.locator("#di-count")).to_contain_text("5 / 5")
    page.goto(BOOK + "#deepinfer-08")
    page.locator('#deepinfer [data-write="w08"]').click()
    expect(page.locator("#quick-text")).to_have_value("专题 08 实验结论")


def check_di_stops(page: Page):
    page.goto(BOOK + "#deepinfer-11")
    unit = page.locator('[data-di-unit="11"]')
    expect(unit).to_be_visible()
    video = unit.locator(".video-link").first
    unit.locator("[data-stamp]").first.click()
    page.locator("#stamp-time").fill("59:30")
    page.locator("#save-stamp").click()
    page.reload()
    expect(video).to_have_attribute("href", re.compile(r"t=3570$"))
    expect(page.locator("#di-resume")).to_have_attribute("href", "#deepinfer-11")
    page.goto(BOOK + "#home")
    expect(page.locator("#startlink")).to_have_attribute("href", "#w01-A")
    page.goto(BOOK + "#deepinfer-11")
    unit.locator("[data-seen]").first.click()
    expect(video).to_have_attribute("href", re.compile(r"t=3291$"))
    expect(page.locator("#di-count")).to_contain_text("0 / 5")
    page.locator("#search").click()
    page.locator("#query").fill("DeepInfer DSpark")
    page.keyboard.press("Enter")
    expect(unit.locator("h2")).to_be_in_viewport()


def check_di_lab(page: Page):
    page.set_viewport_size({"width": 320, "height": 730})
    page.goto(BOOK + "#deepinfer-trace")
    expect(page.locator("#di-route")).to_be_visible()
    page.locator("#di-route button").last.click()
    expect(page.locator("#di-route li:visible")).to_contain_text("flush_inflight_reqs")
    page.goto(BOOK + "#deepinfer-12")
    expect(page.locator("#di-tps")).to_have_text("240")
    page.locator("#di-load").select_option("16")
    expect(page.locator("#di-speed")).to_have_text("45")
    expect(page.locator("#di-tps")).to_have_text("360")
    page.locator("#di-rate").press("End")
    expect(page.locator("#di-tps")).to_have_text("720")
    page.locator("#di-varlen").check()
    expect(page.locator("#di-rate")).to_be_disabled()
    expect(page.locator("#di-tps")).to_have_text("—")
    for el in page.locator("#deepinfer details").all():
        el.evaluate("d=>d.open=true")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_di_editor(page: Page):
    from urllib.parse import unquote, urlsplit

    page.goto(BOOK + "#deepinfer")
    chooser = page.locator("#di-editor")
    expect(chooser).to_be_visible()
    page.locator("#di-scope a").click()
    expect(page.locator("#deepinfer .di-setup .cmd").first).to_be_in_viewport()
    expect(page.locator("#deepinfer .di-setup")).to_contain_text("deepinfer_trace.py")
    page.goto(BOOK + "#deepinfer")
    trigger = page.locator("#di-route li a").first
    original = trigger.get_attribute("href")
    assert original.startswith("https://github.com/deepseek-ai/DeepInfer/blob/")
    for scheme in ("vscode", "cursor"):
        chooser.select_option(scheme)
        href = urlsplit(trigger.get_attribute("href"))
        assert href.scheme == scheme and href.netloc == "file"
        expected = (
            urlsplit(BOOK).path.rsplit("/", 1)[0]
            + "/upstream/DeepInfer/examples/offline_inference.py:32"
        )
        assert unquote(href.path) == unquote(expected)
        expect(trigger).not_to_have_attribute("target", "_blank")
        expect(page.locator('#deepinfer [href*="bilibili.com"]').first).to_have_attribute(
            "href", re.compile("^https://")
        )
    chooser.select_option("web")
    expect(trigger).to_have_attribute("href", original)
    expect(trigger).to_have_attribute("target", "_blank")
    page.route(
        "https://lesson.invalid/**",
        lambda route: route.fulfill(
            path=Path(__file__).resolve().parents[1] / "index.html",
            content_type="text/html; charset=utf-8",
        ),
    )
    page.goto("https://lesson.invalid/sub/index.html#deepinfer")
    expect(chooser).not_to_be_visible()
    expect(trigger).to_have_attribute("href", original)
