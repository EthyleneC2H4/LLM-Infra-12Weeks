"""可选的学习路径验收。请使用临时浏览器配置，见 guide/check_reader.py。"""

import json
import re
from pathlib import Path

from playwright.sync_api import Page, expect

ROOT = Path(__file__).resolve().parents[1]
BOOK = (ROOT / "index.html").as_uri()


def check_first_session(page: Page):
    page.goto(BOOK + "#home")
    page.locator("#startlink").click()
    expect(page.locator("#begin")).to_be_in_viewport()
    page.locator("#begin [data-labels]").click()
    page.locator("#shift-labels").fill("4082=")
    page.reload()
    page.locator("#begin [data-labels]").click()
    expect(page.locator("#shift-labels")).to_have_value("4082=")
    page.locator("#shift-labels").fill("4082=4082;")
    page.locator("#shift-target").fill("4")
    page.locator("#shift-shape").fill("2,10,13")
    page.locator("#labels button[type=submit]").click()
    expect(page.locator("#shift-feedback")).to_contain_text("全部正确")
    page.keyboard.press("Escape")
    page.goto(BOOK + "#home")
    page.reload()
    expect(page.locator("#startlink")).to_have_attribute("href", "#w01-step3")
    page.locator("#startlink").click()
    expect(page.locator("#begin .cmd")).to_be_in_viewport()
    page.locator("#w01-labels").click()
    expect(page.locator("#shift-target")).to_have_value("4")
    expect(page.locator("#shift-feedback")).to_contain_text("全部正确")
    page.locator("#shift-next").click()
    expect(page.locator("#w01-step3")).to_be_focused()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")


def check_response_isolation(page: Page):
    page.goto(BOOK + "#w01-A")
    page.locator("#notew01").fill("我的独立周记")
    page.locator("#w01-q1").click()
    text = page.locator("#quick-text")
    expect(text).to_have_value("")
    text.fill("第一道题的草稿")
    page.keyboard.press("Escape")
    page.locator("#w01-q2").click()
    expect(text).to_have_value("")
    text.fill("第二道题的回答")
    page.keyboard.press("Escape")
    page.reload()
    expect(page.locator("#notew01")).to_have_value("我的独立周记")
    page.locator("#w01-q1").click()
    expect(text).to_have_value("第一道题的草稿")
    page.locator("#task-answer").click()
    expect(page.locator("#s01-lab")).to_be_focused()
    page.locator("#return-task").click()
    expect(text).to_have_value("第一道题的草稿")
    page.keyboard.press("Escape")
    page.goto(BOOK + "#notebook")
    page.locator("[data-journal=w01] .responses summary").click()
    expect(page.locator("[data-journal=w01] .responses")).to_contain_text("第二道题的回答")
    for selector in [".export", ".backup"]:
        with page.expect_download() as download:
            page.locator("#notebook " + selector).click()
        path = download.value.path()
        value = path.read_text(encoding="utf8")
        for item in ["我的独立周记", "第一道题的草稿", "第二道题的回答"]:
            assert item in value
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(path)
    page.goto(BOOK + "#w01-A")
    page.locator("#w01-q2").click()
    expect(text).to_have_value("第二道题的回答")


def check_next_action(page: Page):
    page.goto(BOOK + "#w01-A")
    for btn in page.locator("#w01 .playlist").first.locator("[data-seen]").all():
        btn.click()
    page.goto(BOOK + "#home")
    page.reload()
    page.locator("#startlink").click()
    expect(page.locator("#w01-taskA")).to_be_in_viewport()
    page.locator("#w01 [data-check=w01A]").check()
    step = page.locator("[data-jump=w01A] span").first
    assert step.evaluate(
        "n=>getComputedStyle(n).color!==getComputedStyle(n).backgroundColor"
    ), "完成后 A 课标签不可辨认"
    page.locator("#w01 .lesson-end a").first.click()
    expect(page.locator("#w01B")).to_be_focused()
    expect(page.locator("#nprogress")).to_have_text("1 / 48")


def check_comparison(page: Page):
    page.goto(BOOK + "#w02-C")
    readout = page.locator("#w02 .readout")
    expect(readout).to_be_visible()
    readout.locator("summary").click()
    row = readout.locator("tbody tr").filter(has_text="训练集整串正确率")
    expect(row).to_contain_text("100%")
    expect(row).to_contain_text("0%")
    picker = readout.locator("input[type=file]")
    files = [ROOT / "examples/w02/w02-base.json", ROOT / "examples/w02/w02-freeze.json"]
    picker.set_input_files([files[0], ROOT / "examples/w01/w01-zero.json"])
    expect(readout.locator("[role=alert]")).to_be_visible()
    assert "100%" in row.inner_text()
    example = json.loads(files[0].read_text(encoding="utf-8"))
    example["result"]["train"]["exact"] = 0.375
    own = {
        "name": "mine.json",
        "mimeType": "application/json",
        "buffer": json.dumps(example).encode(),
    }
    control = {
        "name": "control.json",
        "mimeType": "application/json",
        "buffer": files[1].read_bytes(),
    }
    picker.set_input_files([control, own])
    expect(row).to_contain_text("37.5%")
    assert "0.375" not in page.evaluate("JSON.stringify(localStorage)")
    readout.locator("[data-examples]").click()
    expect(row).to_contain_text("100%")


def check_gates_and_handoffs(page: Page):
    for n in (4, 8, 12):
        week = f"w{n:02}"
        page.goto(BOOK + "#" + week + "-D")
        gate = page.locator(f"#{week} .gate-callout")
        expect(gate).to_be_visible()
        assert gate.evaluate("""el=>Boolean(el.compareDocumentPosition(
            el.closest('article').querySelector('[data-check$=D]')) & Node.DOCUMENT_POSITION_FOLLOWING)""")
        gate.locator('a[href^="#review-gate"]').click()
        expect(page.locator(f"#review-gate{n // 4}")).to_be_focused()
        page.locator(f'.gate-links [href="#{week}-finish"]').click()
        expect(page.locator(f"#{week}-finish")).to_be_in_viewport()


def check_video_continuity(page: Page):
    page.goto(BOOK + "#w01-A")
    page.locator('#begin [data-place="4"]').click()
    page.goto(BOOK + "#home")
    page.reload()
    expect(page.locator("#startvideo")).to_have_attribute("href", re.compile(r"t=1331s$"))
    page.locator("#startlink").click()
    page.locator("#begin [data-write]").click()
    page.locator("#quick-text").fill("用前一个字符预测后一个字符。")
    page.locator("#quick .primary").click()
    page.goto(BOOK + "#home")
    page.reload()
    expect(page.locator("#startvideo")).to_have_attribute("href", re.compile(r"t=2093s$"))
    page.locator("#startlink").click()
    expect(page.locator("#w01 .video-link").first).to_be_in_viewport()
    page.locator("#w01 [data-seen]").first.click()
    page.goto(BOOK + "#home")
    page.locator("#startlink").click()
    expect(page.locator("#w01 .video-link").nth(1)).to_be_in_viewport()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")


def check_assignment_help(page: Page):
    page.goto(BOOK + "#w01-D")
    expect(page.locator("#w01 .worked-input")).to_be_visible()
    page.locator("#w01 .worked-input summary").click()
    expect(page.locator("#w01 .worked-input")).to_contain_text("([9, 3, 4], [3, 4, 1])")
    expect(page.locator("#w01 .test-guide")).to_contain_text("0/1")
    expect(page.locator("#w01 .test-guide")).to_contain_text("1/1")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")


def check_full_path(page: Page):
    page.goto(BOOK + "#home")
    page.locator("#startlink").click()
    seen = 0
    for n in range(1, 13):
        w = f"w{n:02}"
        for j, letter in enumerate("ABCD"):
            heading = page.locator("#" + w + letter)
            expect(heading).to_be_visible()
            if letter in "AB":
                playlist = page.locator("#" + w + " .playlist").nth(j)
                for video in playlist.locator(".clip").all():
                    assert (
                        video.locator(".video-link")
                        .get_attribute("href")
                        .startswith("https://www.youtube.com/watch?")
                    )
                    video.locator(".clip-task").click()
                    page.locator("#quick-text").fill(f"{w}-{letter} 练习 {seen + 1}")
                    page.locator("#quick .primary").click()
                    video.locator("[data-seen]").click()
                    seen += 1
                expect(page.locator(f'[data-video-count="{w}{letter}"]')).to_contain_text(
                    str(playlist.locator(".clip").count()) + "/"
                )
            elif letter == "C":
                panel = page.locator(f"#{w} .readout")
                panel.locator("summary").click()
                assert panel.locator("tbody td").count() >= 6
                panel.locator("[data-write]").click()
                page.locator("#quick-text").fill("记下本次对照的观察")
                page.keyboard.press("Escape")
            else:
                page.locator(f"#{w} .worked-input summary").click()
                page.locator(f"#{w} .starter-links [data-starter]").click()
                expect(page.locator("#assignment-name")).to_contain_text("def " + w + "(")
                page.keyboard.press("Escape")
                if n % 4 == 0:
                    page.locator(f"#{w} .gate-callout [href^='#review-gate']").click()
                    page.locator(f'[href="#{w}-finish"]').click()
            box = page.locator(f"#{w} [data-check={w}{letter}]")
            box.check()
            expect(page.locator("#nprogress")).to_have_text(f"{4 * (n - 1) + j + 1} / 48")
            advance = page.locator(f"#{w} .lesson-end").nth(j).locator("a")
            advance.click()
            target = "#note" + w if letter == "D" else "#" + w + "ABCD"[j + 1]
            expect(page.locator(target)).to_be_focused()
            expect(page.locator(target)).to_be_in_viewport()
        page.locator(f"#{w} .footbar a.primary").click()
    assert seen == 36
    expect(page.locator("#review")).to_be_visible()
    page.goto(BOOK + "#home")
    page.reload()
    expect(page.locator("#startlink")).to_have_attribute("href", "#review")
    expect(page.locator("#nprogress")).to_have_text("48 / 48")


def check_explanation_and_retry(page: Page):
    page.set_viewport_size({"width": 320, "height": 670})
    page.goto(BOOK + "#w01-A")
    page.locator("#w01-q1").click()
    key = page.locator("#task-solution")
    expect(key).to_be_visible()
    assert not key.evaluate("d=>d.open")
    key.locator("summary").click()
    expect(key).to_contain_text("^0017=0017")
    expect(key).to_contain_text("0017=0017;")
    page.keyboard.press("Escape")
    page.locator("#w01-q2").click()
    assert not key.evaluate("d=>d.open")
    assert "0017" not in key.text_content()
    page.keyboard.press("Escape")
    page.locator("#w01-labels").click()
    for field, value in [
        ("#shift-labels", "0000000000"),
        ("#shift-target", "0"),
        ("#shift-shape", "2 11 3"),
    ]:
        page.locator(field).fill(value)
    page.locator("#labels button[type=submit]").click()
    expect(page.locator("#labels [data-close]")).to_be_in_viewport()
    expect(page.locator("#labels button[type=submit]")).to_be_in_viewport()
    expect(page.locator("#shift-feedback")).to_be_in_viewport()


def check_prediction_visible_while_reviewing(page: Page):
    page.goto(BOOK + "#w08-C")
    page.locator('[data-entry="w08-predict"]').click()
    page.locator("#quick-text").fill("我猜每片变窄")
    page.keyboard.press("Escape")
    page.locator("#w08 .readout summary").click()
    page.locator('[data-entry="w08-observe"]').click()
    expect(page.locator("#quick-text")).to_have_value("")
    expect(page.locator("#quick-context")).to_contain_text("我猜每片变窄")
    expect(page.locator("#quick-context")).to_contain_text("16 × 8")
    page.keyboard.press("Escape")
    page.locator("#w08-q1").click()
    expect(page.locator("#quick-context")).not_to_be_visible()


def check_existing_records(page: Page):
    page.goto(BOOK + "#notebook")
    data = {
        "format": "llminfra.12weeks.v1",
        "progress": {
            "done": {"w02A": True},
            "notes": {"w01": "老周记 <a>保留原样</a>"},
            "answers": {"w01": "B"},
            "seen": {"nbBCi6SZ8hE_377s": True},
            "stops": {"kCc8FmEb1nY_472s": 900},
        },
    }
    # Simulate a reader returning to the same site after the project was renamed.
    page.evaluate(
        """d => {
          localStorage.setItem(d.format, JSON.stringify(d.progress));
          localStorage.setItem("llminfra.theme","dark");
        }""",
        data,
    )
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(page.locator("#notew01")).to_have_value(data["progress"]["notes"]["w01"])
    expect(page.locator("#nprogress")).to_have_text("1 / 48")
    page.evaluate("localStorage.clear()")
    page.reload()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(
        {
            "name": "legacy.json",
            "mimeType": "application/json",
            "buffer": json.dumps(data).encode(),
        }
    )
    expect(page.locator("#notew01")).to_have_value(data["progress"]["notes"]["w01"])
    expect(page.locator("#nprogress")).to_have_text("1 / 48")
    page.goto(BOOK + "#home")
    expect(page.locator("#startvideo")).to_have_attribute("href", re.compile("t=900s$"))
    page.goto(BOOK + "#w01-A")
    page.locator('#begin [data-place="4"]').click()
    page.goto(BOOK + "#home")
    page.reload()
    expect(page.locator("#startvideo")).to_have_attribute("href", re.compile("t=1331s$"))
    page.goto(BOOK + "#w01-A")
    page.locator("#w01 [data-stamp]").first.click()
    page.locator("#stamp-time").fill("31:00")
    page.locator("#save-stamp").click()
    page.goto(BOOK + "#home")
    expect(page.locator("#startvideo")).to_have_attribute("href", re.compile("t=1860s$"))
    page.goto(BOOK + "#notebook")
    with page.expect_download() as notes:
        page.locator("#notebook .export").click()
    assert notes.value.suggested_filename == "从词元到集群-周记.md"
    assert notes.value.path().read_text(encoding="utf8").startswith("# 从词元到集群 · 学习周记")
    with page.expect_download() as dl:
        page.locator("#notebook .backup").click()
    assert dl.value.suggested_filename == "从词元到集群-学习备份.json"
    exported = json.loads(dl.value.path().read_text(encoding="utf8"))
    assert exported["format"] == "token-to-cluster.progress.v1"
    saved = exported["progress"]
    for k in ["notes", "answers", "done", "seen"]:
        assert data["progress"][k] == saved[k]
    assert saved["stops"]["kCc8FmEb1nY_472s"] == 1860


def check_help_near_first_run(page: Page):
    page.goto(BOOK + "#w01-step3")
    expect(page.locator("#w01-step3 .run-help")).to_be_visible()
    page.locator("#w01-step3 .run-help summary").click()
    expect(page.locator("#w01-step3 .run-help")).to_contain_text("ModuleNotFoundError")
    expect(page.locator("#w01-step3 .run-help a[href='#labs-start']")).to_be_visible()
    for w in ("w02", "w09", "w12"):
        page.goto(BOOK + "#" + w + "-A")
        glossary = page.locator(f"#{w} .terms")
        expect(glossary).to_be_in_viewport()
        glossary.locator("summary").click()
        expect(glossary.locator("li").first).to_be_visible()


def check_early_stop(page: Page):
    page.goto(BOOK + "#w01-A")
    early = page.locator("#w01-step1 [data-intro-stamp]")
    expect(early).to_be_visible()
    early.click()
    page.locator("#stamp-time").fill("12:00")
    page.locator("#save-stamp").click()
    page.goto(BOOK + "#home")
    expect(page.locator("#startlink")).to_have_attribute("href", "#w01-step1")
    page.locator("#startlink").click()
    expect(page.locator("#w01-step1 a").first).to_have_attribute("href", re.compile("t=720s$"))
    expect(page.locator("#w01 .video-link").first).to_have_attribute(
        "href", re.compile("t=2093s$")
    )
    page.locator("#w01-step4 [data-intro-stamp]").click()
    page.locator("#stamp-time").fill("28:00")
    page.locator("#save-stamp").click()
    page.goto(BOOK + "#home")
    expect(page.locator("#startlink")).to_have_attribute("href", "#w01-step4")
    page.locator("#startlink").click()
    expect(page.locator("#w01-step4 a").first).to_have_attribute("href", re.compile("t=1680s$"))
    page.locator("#w01-step4 [data-intro-stamp]").click()
    page.locator("#clear-stamp").click()
    expect(page.locator("#w01-step4 a").first).to_have_attribute("href", re.compile("t=1331s$"))


def check_long_response_controls(page: Page):
    page.set_viewport_size({"width": 320, "height": 670})
    page.goto(BOOK + "#w01-A")
    page.locator("#w01-q1").click()
    page.locator("#task-solution summary").click()
    accept = page.locator("#quick .primary")
    expect(accept).to_be_in_viewport(ratio=0.95)
    page.keyboard.press("Escape")
    page.goto(BOOK + "#review-gate1")
    page.locator('#review [data-entry="w04-gate"]').click()
    requirements = page.locator("#quick-context details")
    expect(requirements).to_be_visible()
    requirements.locator("summary").click()
    expect(requirements.locator("li")).to_have_count(3)
    expect(accept).to_be_in_viewport(ratio=0.95)
    accept.click()
    expect(page.locator("#quick")).not_to_be_visible()


def check_narrow_observation(page: Page):
    page.set_viewport_size({"width": 320, "height": 645})
    page.goto(BOOK + "#w02-C")
    page.locator('[data-entry="w02-predict"]').click()
    page.locator("#quick-text").fill("我的预测很长，比较梯度和损失。" * 30)
    page.keyboard.press("Escape")
    page.locator("#w02 .readout summary").click()
    page.locator('[data-entry="w02-observe"]').click()
    box = page.locator("#quick-text")
    expect(box).to_be_in_viewport(ratio=0.9)
    expect(page.locator("#quick .primary")).to_be_in_viewport(ratio=0.95)
    box.fill("我的实验观察")
    page.locator("#quick .primary").click()
    page.locator('[data-entry="w02-observe"]').click()
    expect(box).to_have_value("我的实验观察")
