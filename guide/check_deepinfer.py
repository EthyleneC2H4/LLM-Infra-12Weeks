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
        sources = unit.locator('[data-file="labs/deepinfer_lab.py"]')
        assert sources.count() > 0
        for source in sources.all():
            function = source.inner_text().strip()
            source.click()
            expect(page.locator("#previewbody mark")).to_contain_text(f"def {function}(")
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
    expect(page.locator("#di-resume")).to_have_attribute("href", "#deepinfer-lab3291")
    unit.locator("[data-stamp]").last.click()
    page.locator("#stamp-time").fill("1:40:20")
    page.locator("#save-stamp").click()
    page.goto(BOOK + "#deepinfer")
    page.locator("#di-resume").click()
    expect(unit.locator(".video-link").last).to_be_in_viewport()
    expect(unit.locator(".video-link").last).to_have_attribute("href", re.compile("t=6020$"))
    expect(unit.locator(".di-pause").last).to_have_attribute("href", re.compile("t=6035$"))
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
    page.goto(BOOK + "#deepinfer-window")
    position = page.locator("#di-position")
    expect(position).to_be_in_viewport()
    position.press("Home")
    expect(page.locator("#di-keys")).to_contain_text("没有可见位置")
    for _ in range(3):
        position.press("ArrowRight")
    expect(page.locator("#di-keys")).to_contain_text("只剩位置 3")
    position.press("End")
    expect(page.locator("#di-keys")).to_contain_text("5、6、7")
    page.goto(BOOK + "#deepinfer-result7207")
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
        previous = page.locator('#deepinfer a[href*="/DeepInfer/blob/9bd9cf2"]')
        assert previous.count() >= 4
        for a in previous.all():
            expect(a).to_have_attribute("target", "_blank")
        current = page.locator("#deepinfer .di-cue [data-di-local]")
        assert current.count() >= 9
        for source in current.all():
            expect(source).to_have_attribute(
                "href", re.compile("^" + scheme + r"://file/.+/upstream/DeepInfer/.+:\d+$")
            )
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


def check_di_journey(page: Page):
    """Follow the published order in a blank mobile profile and inspect each answer."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(BOOK + "#deepinfer")
    resume = page.locator("#di-resume")
    expect(resume).to_have_attribute("href", "#deepinfer-start")
    resume.click()
    expect(page.locator("#deepinfer-start")).to_be_in_viewport()
    page.locator('#deepinfer-start ~ p a[href="#deepinfer-trace"]').first.click()
    for i, step in enumerate(page.locator("#di-route button").all()):
        step.click()
        expect(page.locator("#di-route li:visible a").first).to_have_text(
            step.inner_text().strip().lstrip(str(i + 1)).strip()
        )
    page.locator('#di-route ~ p a[href="#deepinfer-08"]').first.click()

    lessons = [
        ("08", [(2603, "B", "8"), (4426, "C", "E4")]),
        ("09", [(3900, "C", "129"), (6224, "A", "24,576")]),
        ("10", [(5190, "B", "136 B")]),
        ("11", [(3291, "A", "无"), (5744, "B", "无定义")]),
        ("12", [(7207, "A", "240"), (7785, "C", "请求 51")]),
    ]
    for week, steps in lessons:
        unit = page.locator(f'[data-di-unit="{week}"]')
        expect(unit.locator("h2")).to_be_in_viewport()
        for start, choice, last_value in steps:
            clip = page.locator(f"#deepinfer-watch{start}")
            expect(clip.locator(".video-link")).to_have_attribute(
                "href", re.compile(f"t={start}$")
            )
            expect(clip.locator(".di-pause")).to_have_attribute("target", "_blank")
            if start != 5190:
                clip.locator("[data-seen]").click()
                expect(resume).to_have_attribute("href", f"#deepinfer-lab{start}")
            clip.locator(".di-try").click()
            prompt = page.locator(f"#deepinfer-lab{start}")
            expect(prompt.locator(".di-premise")).to_be_in_viewport()
            answer = page.locator(f"#deepinfer-result{start}")
            expect(answer.locator(".di-replay")).not_to_be_visible()
            wrong = prompt.locator(f'[data-di-choice]:not([data-di-choice="{choice}"])').first
            wrong.click()
            expect(prompt.locator(".di-feedback")).to_contain_text("再试一次")
            if start == 2603:
                page.reload()
                expect(wrong).to_have_attribute("aria-pressed", "true")
                expect(resume).to_have_attribute("href", f"#deepinfer-lab{start}")
            prompt.locator("[data-di-retry]").click()
            expect(prompt.locator(".di-feedback")).to_be_empty()
            prompt.locator(f'[data-di-choice="{choice}"]').click()
            expect(prompt.locator(".di-feedback")).to_contain_text("答对了")
            answer.locator(":scope > summary").click()
            if start == 7207:
                expect(page.locator("#di-tps")).to_have_text(last_value)
            else:
                controls = answer.locator(".di-replay [role=group] button")
                controls.last.click()
                frame = answer.locator(".di-frame:visible")
                expect(frame).to_contain_text(last_value)
                frame.locator("a").first.click()
                marker = (
                    "1,64,4,True,51,"
                    if start == 7785
                    else "python3 labs/deepinfer_lab.py " + week
                )
                expect(page.locator("#previewbody mark")).to_contain_text(marker)
                expect(page.locator("#previewbody mark")).to_be_in_viewport()
                page.keyboard.press("Escape")
                controls.last.press("Home")
                expect(controls.first).to_have_attribute("aria-pressed", "true")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            answer.locator(":scope > summary").click()
            advance = unit.locator(f'[data-di-advance$="_{start}"]')
            advance.click()
            expect(clip.locator("[data-seen]")).to_have_attribute("aria-pressed", "true")
            if start != steps[-1][0]:
                following = steps[-1][0]
                expect(page.locator(f"#deepinfer-watch{following}")).to_be_in_viewport()
            else:
                expect(resume).to_have_attribute("href", f"#deepinfer-recall{week}")
                expect(page.locator(f"#deepinfer-recall{week}")).to_be_in_viewport()
        unit.locator("[data-di-check]").check()
        unit.locator(".di-end a").last.click()
    expect(page.locator("#deepinfer-finish")).to_be_in_viewport()
    expect(page.locator("#di-drills")).to_have_text("已答 9 / 9")
    expect(page.locator("#di-count")).to_contain_text("5 / 5")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    expect(resume).to_have_attribute("href", "#deepinfer-finish")
    page.locator('[data-entry="w12-deepinfer-final"]').click()
    page.locator("#quick-text").fill("专题验收 · 对齐同一请求")
    page.keyboard.press("Escape")
    page.goto(BOOK + "#notebook")
    with page.expect_download() as dl:
        page.locator("#notebook .export").click()
    text = dl.value.path().read_text(encoding="utf-8")
    assert "专题验收 · 对齐同一请求" in text and text.count("[暂停复查]") == 9
    with page.expect_download() as dl:
        page.locator("#notebook .backup").click()
    backup = dl.value.path()
    dump = json.loads(backup.read_text(encoding="utf-8"))
    assert len(dump["progress"]["diAnswers"]) == 9
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(backup)
    expect(page.locator("#di-drills")).to_have_text("已答 9 / 9")
    page.goto(BOOK + "#deepinfer-lab3900")
    expect(page.locator("#deepinfer-lab3900 .di-feedback")).to_contain_text("答对了")

    # Older backups contain notes and viewed clips but no per-clip predictions.
    old = dump["progress"]
    del old["diAnswers"]
    old["responses"].pop("w12-deepinfer-final")
    old["responses"]["w09-deepinfer"] = "旧版笔记"
    page.goto(BOOK + "#notebook")
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(
        {
            "name": "old.json",
            "mimeType": "application/json",
            "buffer": json.dumps(dump).encode(),
        }
    )
    # Wait for the asynchronous file read and confirmation before leaving the page.
    expect(page.locator("#di-drills")).to_have_text("已答 0 / 9")
    page.reload()
    page.goto(BOOK + "#deepinfer-09")
    expect(page.locator("#di-drills")).to_have_text("已答 0 / 9")
    expect(page.locator("#di-count")).to_contain_text("5 / 5")
    expect(page.locator("#deepinfer-watch3900 [data-seen]")).to_have_attribute(
        "aria-pressed", "true"
    )
    page.locator('[data-entry="w09-deepinfer"]').click()
    expect(page.locator("#quick-text")).to_have_value("旧版笔记")
