"""Run with check_reader.py against a temporary learner profile."""

from pathlib import Path

from playwright.sync_api import Page, expect

BOOK = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def check_figures(page: Page):
    page.set_viewport_size({"width": 1440, "height": 920})
    page.goto(BOOK)
    page.locator("#plan-figure").click()
    expect(page.locator("#w01-figure > summary")).to_be_in_viewport()
    expect(page.locator("#chapter-links [aria-current]")).to_have_attribute(
        "href", "#w01-figure"
    )
    with page.expect_download() as result:
        page.locator("#w01-figure a[download]").click()
    saved = result.value
    assert saved.suggested_filename == "01.ipynb"
    assert (
        saved.path().read_bytes()
        == (Path(__file__).resolve().parents[1] / "notebooks" / "01.ipynb").read_bytes()
    )
    saved.delete()
    expect(page.locator("#w01-figure")).to_be_visible()
    page.locator('#w01-figure [data-input="2"]').click()
    expect(page.locator("#w01-figure [data-plot]:visible")).to_contain_text("目标是 0")
    page.locator("#w01-figure .resume-study a").first.click()
    expect(page.locator("#w01-v1")).to_be_in_viewport()
    page.locator("#w01-v1 .see-figure").click()
    expect(page.locator("#w01-figure > summary")).to_be_in_viewport()
    page.locator("#search").click()
    page.locator("#query").fill("D2L 最后一枚输出")
    page.keyboard.press("Enter")
    figure = page.locator("#w09-figure")
    expect(figure.locator("summary").first).to_be_in_viewport()
    figure.locator("[data-input]").first.focus()
    page.keyboard.press("End")
    expect(figure.locator("[data-plot]:visible")).to_contain_text("7,680")
    page.reload()
    expect(figure.locator("[data-input]").last).to_have_attribute(
        "aria-pressed", "true"
    )
    figure.locator(".mini-code summary").click()
    expect(figure.locator("[data-mini-call]")).to_contain_text("step = 5")
    expect(figure.locator("[data-mini-out]")).to_have_text("(10, 7680)")
    figure.locator("[data-file]").click()
    expect(page.locator("#previewbody mark")).to_contain_text("step = ids")
    page.keyboard.press("Escape")
    figure.locator("[data-write]").click()
    page.locator("#quick-text").fill("第六次前向再写入一枚。")
    page.locator("#task-solution summary").click()
    expect(page.locator("#task-solution p")).to_contain_text("8,448")
    page.keyboard.press("Escape")
    page.reload()
    figure.locator("[data-write]").click()
    expect(page.locator("#quick-text")).to_have_value("第六次前向再写入一枚。")
    page.keyboard.press("Escape")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")


def check_compact_contents(page: Page):
    page.set_viewport_size({"width": 360, "height": 760})
    page.goto(BOOK + "#w12")
    trigger = page.locator("#chapter-open")
    trigger.click()
    menu = page.locator("#chapter-menu")
    expect(menu).to_be_visible()
    menu.locator('[href="#w12-v4"]').click()
    expect(menu).to_be_hidden()
    expect(page.locator("#w12-v4")).to_be_in_viewport()
    expect(page.locator("#w12-v4")).to_be_focused()
    # locator.click() may scroll the page before clicking an already visible sticky header.
    before = page.evaluate("scrollY")
    bounds = trigger.bounding_box()
    assert bounds and 0 <= bounds["y"] < 60
    page.mouse.click(
        bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2
    )
    expect(menu.locator("[aria-current]")).to_have_attribute("href", "#w12-v4")
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()
    assert abs(page.evaluate("scrollY") - before) < 2
    page.set_viewport_size({"width": 1440, "height": 880})
    expect(page.locator("#book > #chapter-links")).to_be_visible()
    page.locator('#chapter-links [href="#w12-readout"]').click()
    expect(page.locator("#w12-readout > summary")).to_be_in_viewport()
    page.set_viewport_size({"width": 320, "height": 760})
    page.locator("#theme").click()
    for no in range(1, 13):
        key = f"w{no:02}-figure"
        page.evaluate("key => location.hash = key", key)
        panel = page.locator("#" + key)
        buttons = panel.locator("[data-input]")
        expect(buttons.first).to_be_visible()
        for n in range(buttons.count()):
            buttons.nth(n).click()
            expect(panel.locator("[data-plot]:visible")).to_have_attribute(
                "data-plot", str(n + 1)
            )
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), key
            assert panel.locator("figure:visible").evaluate(
                "el=>el.scrollWidth<=el.clientWidth+1"
            ), key
