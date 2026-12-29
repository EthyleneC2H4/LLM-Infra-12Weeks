"""Offline walk through the paper map, its six studies and the bookmark handoff."""

import json
from pathlib import Path

from check_location import copied
from playwright.sync_api import Page, expect

ROOT = Path(__file__).resolve().parents[1]
BOOK = (ROOT / "index.html").as_uri()


def check_frontier(page: Page):
    # Inspect the reader's copy fallback, without changing the system clipboard.
    page.add_init_script('Object.defineProperty(navigator, "clipboard", {value: undefined})')
    page.goto(BOOK + "#home")
    page.locator('#home a[href="#frontier"]').first.click()
    expect(page.locator("#paper-map")).to_be_visible()
    expect(page.locator("#paper-progress")).to_contain_text("0 / 6")
    expect(page.locator("[data-paper]:visible")).to_have_count(0)
    expect(page.locator("#paper-map img")).to_have_count(3)
    page.locator("#paper-resume").click()
    for i, (key, last, fn) in enumerate(
        [
            ("fa4", "1/512", "rescale"),
            ("fsdp", "被切开", "shard"),
            ("moe", "16 ms", "overlap"),
            ("roll", "39", "tail_batches"),
            ("rag", "2,520", "reuse"),
            ("pd", "8 条/秒", "capacity"),
        ]
    ):
        current = page.locator(f'[data-paper="{key}"]')
        expect(current).to_be_visible()
        expect(page.locator("[data-paper]:visible")).to_have_count(1)
        expect(page.locator("#paper-select")).to_have_value(key)
        expect(current.locator("h2")).to_be_in_viewport()
        expect(current.locator("details[open]")).to_have_count(0)
        options = current.locator("[data-scenario]")
        options.first.press("End")
        expect(options.last).to_have_attribute("aria-pressed", "true")
        expect(current.locator(".paper-output:visible")).to_contain_text(last)
        options.last.press("ArrowRight")
        expect(options.first).to_have_attribute("aria-pressed", "true")
        current.locator("details").first.locator("summary").click()
        expect(current.locator("details[open]")).to_contain_text("工程落点")
        current.locator("details").nth(1).locator("summary").click()
        for j, button in enumerate(options.all(), 1):
            button.click()
            expect(current.locator(".paper-call")).to_have_text(
                button.get_attribute("data-call")
            )
            expect(current.locator(".paper-example-name")).to_have_text(
                button.locator(".scenario-name").inner_text()
            )
            demo = copied(page, f'[data-paper="{key}"] .paper-code .copy')
            assert demo.startswith("def " + fn + "(")
            assert demo.endswith("\n\n" + button.get_attribute("data-call"))
            single = copied(page, f'[data-paper="{key}"] .cmd:visible .copy')
            assert single.endswith(f"labs/frontier.py {key} --case {j}")
            expect(current.locator(".paper-output img:visible")).to_have_count(1)
            pivot = current.locator(".paper-function [data-current-line]")
            expect(pivot).to_have_attribute("data-trace-line", str(j - 1))
            expect(current.locator("[data-source-step] code")).to_have_text(
                pivot.text_content().strip()
            )
            report = current.locator(".paper-output:visible [data-result]")
            report.click()
            expect(page.locator("#previewbody mark")).to_contain_text(
                '"' + report.get_attribute("data-result") + '"'
            )
            expect(page.locator("#preview-context")).to_contain_text(f"第 {j} 组")
            page.keyboard.press("Escape")
        current.locator('.paper-implementation [data-file="labs/frontier.py"]').click()
        expect(page.locator("#previewbody mark")).to_contain_text("def " + fn)
        page.keyboard.press("Escape")
        current.locator(".paper-all").click()
        expect(page.locator("#previewbody mark")).to_contain_text('"' + key + '"')
        page.keyboard.press("Escape")
        if i == 0:
            current.locator("[data-write]").click()
            page.locator("#quick-text").fill("只核对内核，不外推服务延迟")
            page.keyboard.press("Escape")
        answer = current.locator(".paper-answer")
        expect(answer.locator("p")).to_be_hidden()
        answer.locator("summary").click()
        expect(answer.locator("p")).to_be_visible()
        current.locator("[data-frontier-check]").check()
        current.locator(".paper-end a").click()
    expect(page.locator("#paper-map")).to_be_visible()
    expect(page.locator("#paper-progress")).to_contain_text("6 / 6")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    page.reload()
    expect(page.locator("#paper-progress")).to_contain_text("6 / 6")
    page.goto(BOOK + "#notebook")
    with page.expect_download() as file:
        page.locator("#notebook .export").click()
    doc = file.value.path().read_text(encoding="utf-8")
    assert "只核对内核，不外推服务延迟" in doc
    assert "前沿系统精读" in doc and "MegaScale-MoE" in doc
    with page.expect_download() as file:
        page.locator("#notebook .backup").click()
    saved = file.value.path()
    data = json.loads(saved.read_text(encoding="utf-8"))
    assert sum(data["progress"]["papers"].values()) == 6
    del data["progress"]["papers"]
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(
        {
            "name": "old.json",
            "mimeType": "application/json",
            "buffer": json.dumps(data).encode(),
        }
    )
    expect(page.locator("#paper-progress")).to_contain_text("0 / 6")
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(saved)
    expect(page.locator("#paper-progress")).to_contain_text("6 / 6")


def check_paper_links(page: Page):
    page.set_viewport_size({"width": 320, "height": 740})
    page.goto(BOOK + "#frontier-rag")
    expect(page.locator('[data-paper="rag"]')).to_be_visible()
    page.locator('[data-paper="rag"] [data-concept="rag"]').click()
    expect(page.locator("#k-title")).to_have_text("检索增强生成")
    page.keyboard.press("Escape")
    page.locator("#paper-select").select_option("roll")
    expect(page.locator('[data-paper="roll"]')).to_be_visible()
    page.go_back()
    expect(page.locator('[data-paper="rag"]')).to_be_visible()
    page.locator("#theme").click()
    for key in ["fa4", "fsdp", "moe", "roll", "rag", "pd"]:
        page.goto(BOOK + "#frontier-" + key)
        unit = page.locator(f'[data-paper="{key}"]')
        expect(unit).to_be_visible()
        for img in unit.locator("figure img").all():
            assert img.evaluate("async img=>{await img.decode();return img.naturalWidth>0}")
        unit.locator("details").evaluate_all("items=>items.forEach(d=>d.open=true)")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), key
    for title, key in [
        ("FlashAttention-4", "fa4"),
        ("veScale-FSDP", "fsdp"),
        ("MegaScale-MoE", "moe"),
        ("RollPacker", "roll"),
        ("Beyond the Buzz", "pd"),
        ("ContextPilot", "rag"),
    ]:
        page.locator("#search").click()
        page.locator("#query").fill(title)
        expect(page.locator("#matches .selected")).to_have_attribute("href", "#frontier-" + key)
        page.keyboard.press("Enter")
        expect(page.locator(f'[data-paper="{key}"]')).to_be_visible()
        assert title in page.title()
        assert page.locator("#source").get_attribute("href").endswith("Frontier.md#" + key)
    page.locator('#paper-jump a[href="#frontier"]').click()
    page.locator('[data-frontier-link="fsdp"]').click()
    expect(page.locator("#frontier-fsdp")).to_be_in_viewport()
    for key in ("fa4", "fsdp", "moe", "roll", "rag", "pd"):
        page.locator("#paper-jump a").click()
        spot = page.locator(f'.paper-spot[href="#frontier-{key}"]')
        expect(spot).to_be_visible()
        rect = spot.bounding_box()
        assert rect["width"] >= 46 and rect["height"] >= 24
        spot.click()
        expect(page.locator("#frontier-" + key)).to_be_in_viewport()
    page.goto(BOOK + "#topics-rag")
    page.locator('#k-links a[href="#frontier-rag"]').click()
    expect(page.locator("#frontier-rag")).to_be_in_viewport()
    page.locator('[data-paper="rag"] a[href="#w11-extra"]').click()
    expect(page.locator("#w11-extra > summary")).to_be_in_viewport()
    page.locator('#w11 a[href="#frontier-rag"]').click()
    expect(page.locator("#frontier-rag")).to_be_in_viewport()


def check_paper_prediction(page: Page):
    """Follow each prediction through its calculation, traceable line and retry."""
    page.set_viewport_size({"width": 320, "height": 740})
    for key, case, answer in (
        ("fa4", 2, "不变"),
        ("fsdp", 3, "B1"),
        ("moe", 3, "5 ms"),
        ("roll", 3, "固定"),
        ("rag", 3, "2,520"),
        ("pd", 3, "8 条"),
    ):
        page.goto(BOOK + "#frontier-" + key)
        unit = page.locator(f'[data-paper="{key}"]')
        judge = unit.locator('.paper-predict [role="status"]')
        expect(judge).to_be_hidden()
        unit.locator("[data-guess]:not([data-correct])").first.click()
        expect(judge).to_be_visible()
        expect(judge).to_contain_text("再想")
        right = unit.locator("[data-correct]")
        expect(right).to_contain_text(answer)
        right.click()
        expect(judge).to_contain_text("答对")
        expect(unit.locator('[data-scenario][aria-pressed="true"]')).to_have_attribute(
            "data-scenario", str(case - 1)
        )
        picture = unit.locator(".paper-output:visible img").get_attribute("alt")
        unit.locator("[data-source-step]").click()
        expect(unit.locator(".paper-function [data-current-line]")).to_be_in_viewport()
        expect(unit.locator(".paper-function [data-current-line]")).to_be_focused()
        assert unit.locator(".paper-function [data-current-line]").evaluate(
            """line => {
              const r = line.getBoundingClientRect(), pre = line.closest('pre').getBoundingClientRect();
              return r.left >= pre.left && r.right <= pre.right;
            }"""
        ), key
        unit.locator("[data-back-case]").click()
        expect(unit.locator('[data-scenario][aria-pressed="true"]')).to_be_in_viewport()
        page.reload()
        expect(unit.locator(".paper-output:visible img")).to_have_attribute("alt", picture)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator("#paper-progress")).to_contain_text("0 / 6")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
