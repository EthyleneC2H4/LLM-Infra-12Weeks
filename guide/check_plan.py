"""Exercise weekly time choices without moving any learner's progress."""

import json
from pathlib import Path

from playwright.sync_api import Page, expect

BOOK = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def check_weekly_choice(page: Page):
    page.goto(BOOK + "#home")
    expect(page.locator("#plan-days a:visible")).to_have_count(4)
    page.locator('[data-hours="home"] [data-budget="7"]').click()
    expect(page.locator("#plan-days a:visible")).to_have_count(5)
    page.locator('#plan-days [href="#w01-transfer"]').click()
    trial = page.locator("#w01-transfer")
    expect(trial.locator(".trial-key summary")).to_be_visible()
    expect(trial.locator(".cmd")).not_to_be_visible()
    trial.locator(".trial-key summary").click()
    expect(trial.locator(".cmd")).to_contain_text("--number 9000")
    trial.locator("[data-entry=w01-transfer]").click()
    page.locator("#quick-text").fill("我会保留连续的三个 0。")
    page.keyboard.press("Escape")
    page.reload()
    expect(page.locator('[data-hours="w01"] [data-budget="7"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    expect(page.locator('[data-hours="w02"] [data-budget="6"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    page.locator('[data-hours="w01"] [data-budget="8"]').click()
    page.goto(BOOK + "#home")
    expect(page.locator("#plan-days a:visible")).to_have_count(6)
    page.locator('#plan-days [href="#w01-extra"]').click()
    expect(page.locator("#w01-extra p").first).to_be_visible()
    page.locator('[data-hours="w01"] [data-budget="6"]').click()
    page.goto(BOOK + "#notebook")
    with page.expect_download() as download:
        page.locator("#notebook .export").click()
    text = download.value.path().read_text(encoding="utf-8")
    assert "我会保留连续的三个 0。" in text
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    page.goto(BOOK + "#w08")
    page.locator('[data-hours=w08] [data-budget="8"]').click()
    page.goto(BOOK + "#notebook")
    with page.expect_download() as download:
        page.locator("#notebook .backup").click()
    path = download.value.path()
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["progress"]["hours"]["w08"] == 8
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#backup-file").set_input_files(path)
    expect(page.locator('[data-hours=w08] [data-budget="8"]')).to_have_attribute(
        "aria-pressed", "true"
    )


def check_trial_route(page: Page):
    page.set_viewport_size({"width": 320, "height": 710})
    page.goto(BOOK + "#w08")
    page.locator('[data-hours=w08] [data-budget="7"]').click()
    page.locator("[data-jump=w08B]").click()
    expect(page.locator("#w08B")).to_contain_text("100 分钟")
    expect(page.locator("#w08B")).to_be_in_viewport()
    page.locator("#w08 [data-check=w08D]").check()
    page.locator("#w08-finish a.advance").click()
    expect(page.locator("#w08-transfer .trial-key summary")).to_be_visible()
    expect(page.locator("#nprogress")).to_have_text("1 / 48")
    for no in range(1, 13):
        week = f"w{no:02}"
        page.goto(BOOK + "#" + week + "-transfer")
        trial = page.locator("#" + week + "-transfer")
        trial.locator(".trial-key summary").click()
        expect(trial.locator(".cmd")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        trial.locator(".trial-key a[data-file]").last.click()
        expect(page.locator("#previewname")).to_contain_text("examples/" + week + "/")
        page.keyboard.press("Escape")
        page.goto(BOOK + "#" + week + "-extra")
        expect(page.locator("#" + week + "-extra p").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def check_controlled_trials(page: Page):
    examples = Path(__file__).resolve().parents[1] / "examples"

    def choose(week, filenames):
        route = BOOK + "#" + week + "-C"
        # WebKit reloads on a second goto of the same URL, clearing in-memory reports.
        if page.url != route:
            page.goto(route)
        panel = page.locator("#" + week + " .readout")
        if not panel.evaluate("e=>e.open"):
            panel.locator("summary").click()
        panel.locator("input[type=file]").set_input_files(
            [examples / week / (week + "-" + t + ".json") for t in filenames]
        )
        return panel

    panel = choose("w03", ["altreset", "alt"])
    expect(panel.locator(".sample-kind")).to_contain_text("种子 7")
    panel = choose("w03", ["noopt", "alt"])
    expect(panel.locator("[role=alert]")).to_be_visible()
    expect(panel.locator(".sample-kind")).to_contain_text("种子 7")
    page.reload()
    expect(panel.locator(".sample-kind")).to_contain_text("种子 42")
    page.goto(BOOK + "#w03-readout")
    expect(panel.locator("table")).to_be_in_viewport()
    for week, base, wrong, valid in [
        ("w06", "t7", "base", "t16"),
        ("w09", "base", "long", "p64"),
    ]:
        panel = choose(week, [base, wrong])
        expect(panel.locator("[role=alert]")).to_contain_text(week + "-" + valid + ".json")
        panel = choose(week, [valid, base])
        expect(panel.locator(".sample-kind")).to_contain_text("我的结果")
    expect(panel.locator("tbody")).to_contain_text("52,224")
