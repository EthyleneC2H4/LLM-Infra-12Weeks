"""在浏览器的空白学习档案中走完整条 Qwen 专题路线。"""

import json
import re
from pathlib import Path

from check_location import copied
from playwright.sync_api import Page, expect

ROOT = Path(__file__).resolve().parents[1]
BOOK = (ROOT / "index.html").as_uri()


def check_qwen_route(page: Page):
    page.set_viewport_size({"width": 390, "height": 840})
    page.add_init_script('Object.defineProperty(navigator, "clipboard", {value: undefined})')
    page.goto(BOOK + "#home")
    page.locator('#home a[href="#qwen"]').first.click()
    expect(page.locator("#q-progress")).to_have_text("0 / 4 周")
    page.locator("#q-next").click()
    expect(page.locator("#qwen-start")).to_be_in_viewport()
    page.locator("#q-class").select_option("B")
    page.locator("#q-level").select_option("0")
    expect(page.locator("#q-verdict")).to_contain_text("0.5")
    page.locator("#q-level").select_option("1")
    expect(page.locator("#q-verdict")).to_contain_text("1 分")
    assert "qwen_lab.py check" in copied(page, "#qwen .cmd .with-path")
    page.goto(BOOK + "#qwen-1")
    first = page.locator(".q-videos .clip").first
    first.locator("[data-stamp]").click()
    page.locator("#stamp-time").fill("37:02")
    page.locator("#save-stamp").click()
    page.reload()
    expect(first.locator(".video-link")).to_have_attribute("href", re.compile("t=2222s$"))
    page.goto(BOOK + "#home")
    expect(page.locator("#startlink")).to_have_attribute("href", "#w01-A")
    page.goto(BOOK + "#qwen")
    page.locator("#q-next").click()
    expect(first).to_be_in_viewport()
    for no in range(1, 5):
        section = page.locator(f'[data-q-unit="{no}"]')
        for clip in section.locator(".clip").all():
            src = clip.locator(".q-cue [data-file]").first
            name = src.inner_text()
            src.click()
            expect(page.locator("#previewbody mark")).to_contain_text("def " + name + "(")
            page.keyboard.press("Escape")
            clip.locator("[data-seen]").click()
        expect(page.locator("#q-next")).to_have_attribute("href", f"#qwen-do{no}")
        for link in section.locator(".q-try").all():
            href = link.get_attribute("href")
            link.click()
            expect(page.locator(href)).to_be_in_viewport()
        assert "qwen_lab.py" in copied(page, f'[data-q-unit="{no}"] .cmd .with-path')
        section.locator(".q-end a", has_text="手写题").click()
        work = section.locator(".q-work")
        expect(work.locator("summary")).to_be_in_viewport()
        expect(work.locator('[data-q-editor="vscode"]')).to_have_attribute(
            "href", re.compile(r"^vscode://file/.+/results/qwen/my_tasks\.py$")
        )
        work.locator('[data-file$="/answers.py"]').click()
        expect(page.locator("#previewbody mark")).to_contain_text("def ")
        page.keyboard.press("Escape")
        work.locator("summary").click()
        if no == 4:
            expect(page.locator(".q-adv").first).to_have_text("+0.75")
            page.locator("#q-equal").click()
            expect(page.locator("#q-adv-hint")).to_contain_text("跳过优化器")
            page.locator("#q-reset").click()
            expect(page.locator(".q-adv").last).to_have_text("-0.75")
        section.locator("[data-write]").click()
        page.locator("#quick-text").fill(f"Qwen 记录 {no}")
        page.keyboard.press("Escape")
        section.locator("[data-q-done]").check()
        section.locator(".q-end a").last.click()
    expect(page.locator("#qwen-board")).to_be_in_viewport()
    expect(page.locator("#q-progress")).to_have_text("4 / 4 周")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    expect(page.locator("#di-count")).to_contain_text("0 / 5")
    page.goto(BOOK + "#notebook")
    with page.expect_download() as file:
        page.locator("#notebook .export").click()
    doc = file.value.path().read_text(encoding="utf-8")
    assert "Qwen 记录 4" in doc and "Qwen 小模型实战" in doc
    with page.expect_download() as backup:
        page.locator("#notebook .backup").click()
    saved = backup.value.path()
    record = json.loads(saved.read_text())["progress"]
    assert sum(record["qwen"].values()) == 4
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(saved)
    expect(page.locator("#q-progress")).to_have_text("4 / 4 周")
    page.reload()
    page.goto(BOOK + "#qwen")
    expect(page.locator("#q-progress")).to_have_text("4 / 4 周")
    page.locator("#q-next").click()
    expect(page.locator("#qwen-board")).to_be_in_viewport()


def check_qwen_results(page: Page):
    page.set_viewport_size({"width": 320, "height": 748})
    page.goto(BOOK + "#qwen-results")
    expect(page.locator(".q-bar")).to_have_count(5)
    page.locator("#q-mode").select_option("longer")
    expect(page.locator(".q-bar")).to_have_count(4)
    expect(page.locator(".q-bar").nth(1)).to_contain_text("13 / 16")
    expect(page.locator(".q-raw:visible a").nth(1)).to_have_attribute(
        "data-file", "examples/qwen/longer/sft.json"
    )
    page.locator("#q-mode").select_option("temperature")
    expect(page.locator(".q-bar")).to_have_count(3)
    page.locator(".q-raw:visible a").last.click()
    expect(page.locator("#previewname")).to_have_text("examples/qwen/hotter/rl.json")
    page.keyboard.press("Escape")
    expect(page.locator(".q-bar").last).to_contain_text("12 / 16")
    expect(page.locator("#q-rollouts")).to_be_visible()
    page.locator("#q-group").select_option("1")
    expect(page.locator("#q-group-rows > div").first).to_contain_text("跳过")
    expect(page.locator("#q-group-rows > div").last).to_contain_text("更新")
    page.locator("#q-mode").select_option("main")
    page.locator("#q-metric").select_option("format_ok")
    expect(page.locator(".q-bar").first).to_contain_text("0 / 16")
    page.locator("#q-forward").click()
    expect(page.locator("#q-case-id")).to_contain_text("2 / 16")
    page.locator("#q-back").click()
    expect(page.locator("#q-answers")).to_contain_text("A0")
    chooser = page.locator("#q-file")
    chooser.set_input_files(ROOT / "examples/qwen/sft.json")
    expect(page.locator(".q-bar")).to_have_count(1)
    expect(page.locator(".q-raw:visible")).to_have_count(0)
    expect(page.locator("#q-source")).to_contain_text("我的报告")
    chooser.set_input_files(ROOT / "examples/qwen/rl.json")
    expect(page.locator(".q-bar")).to_have_count(2)
    chooser.set_input_files(ROOT / "examples/qwen/longer/sft.json")
    expect(page.locator(".q-bar")).to_have_count(3)
    expect(page.locator(".q-bar").last).to_contain_text("longer")
    invalid = json.loads((ROOT / "examples/qwen/base.json").read_text())
    for field, wrong in (("split", "test"), ("task", "changed"), ("metrics", {"n": 1})):
        chooser.set_input_files(
            {
                "name": "report.json",
                "mimeType": "application/json",
                "buffer": json.dumps({**invalid, field: wrong}).encode(),
            }
        )
        expect(page.locator("#q-status")).to_contain_text(
            re.compile("开发集 report.json|汇总计数")
        )
        expect(page.locator(".q-bar")).to_have_count(3)
    page.reload()
    expect(page.locator(".q-bar")).to_have_count(5)
    page.goto(BOOK + "#qwen-cloud")
    # Reading locally must not insert the user's folder into a remote Linux command.
    cloud = page.locator("#qwen .cmd").filter(has_text="download.pytorch.org/whl/cu128")
    expect(cloud.locator(".with-path")).to_have_count(0)
    expect(cloud.locator("code")).to_contain_text(".qwen-venv/bin/python")
    page.locator("#q-rate").fill("3.50")
    page.locator("#q-extra").fill("0.50")
    expect(page.locator("#q-cost")).to_contain_text("2.25")
    page.locator("#q-duration").fill("-3")
    expect(page.locator("#q-cost")).to_contain_text("非负")
    page.locator("#qwen details").evaluate_all("els=>els.forEach(e=>e.open=true)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
