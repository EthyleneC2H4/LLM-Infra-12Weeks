"""Follow a knowledge label from a lesson, a video and the offline review index."""

import json
from pathlib import Path

from playwright.sync_api import Page, expect

BOOK = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def check_knowledge(page: Page):
    page.goto(BOOK + "#w09-C")
    tag = page.locator('#w09C + .knowledge [data-concept="kv"]')
    tag.focus()
    tag.press("Enter")
    card = page.locator("#recall-card")
    expect(card).to_be_visible()
    expect(page.locator("#k-title")).to_have_text("KV Cache")
    expect(page.locator("#k-question")).to_contain_text("6 枚")
    answer = page.locator("#k-answer")
    expect(answer).not_to_be_visible()
    page.locator("#k-reveal summary").click()
    expect(answer).to_contain_text("4 枚")
    page.locator("#k-pin").click()
    expect(page.locator("#k-pin")).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    expect(tag).to_be_focused()
    expect(page.locator("#w09C")).to_be_in_viewport()
    tag.click()
    expect(answer).not_to_be_visible()
    expect(card.locator('a[href="#deepinfer-09"]')).to_have_count(1)
    card.locator('a[href="#qwen-1"]').click()
    expect(page.locator("#qwen-1")).to_be_in_viewport()
    expect(card).not_to_be_visible()
    page.go_back()
    expect(tag).to_be_in_viewport()
    page.goto(BOOK + "#topics")
    page.reload()
    page.locator("#k-only").click()
    expect(page.locator(".k-item:visible")).to_have_count(1)
    page.locator("#topics-kv").click()
    expect(page.locator("#k-pin")).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    page.locator("#k-clear").click()
    page.locator("#k-find").fill("首字延迟")
    expect(page.locator(".k-item:visible")).to_have_count(1)
    page.locator("#topics-ttft").click()
    card.locator('a[href="#w12-C"]').click()
    expect(page.locator("#w12C")).to_be_in_viewport()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    expect(page.locator("#di-count")).to_contain_text("0 / 5")
    expect(page.locator("#q-progress")).to_have_text("0 / 4 周")
    page.goto(BOOK + "#notebook")
    page.locator('#notebook a[href="#topics-saved"]').click()
    expect(page.locator("#k-only")).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".k-item:visible")).to_have_count(1)
    page.goto(BOOK + "#notebook")
    with page.expect_download() as export:
        page.locator("#notebook .export").click()
    md = export.value.path().read_text(encoding="utf-8")
    assert "待复习" in md and "KV Cache" in md and "为什么最后一次前向后缓存" in md
    with page.expect_download() as backup:
        page.locator("#notebook .backup").click()
    saved = backup.value.path()
    data = json.loads(saved.read_text(encoding="utf-8"))
    assert data["progress"]["reviewTags"] == {"kv": True}
    for legacy in (True, False):
        if legacy:
            del data["progress"]["reviewTags"]
        page.once("dialog", lambda d: d.accept())
        page.locator("#backup-file").set_input_files(
            {
                "name": "older.json",
                "mimeType": "application/json",
                "buffer": json.dumps(data).encode(),
            }
            if legacy
            else saved
        )
        expect(page.locator("#k-pinned-count")).to_have_text("0" if legacy else "1")
    page.goto(BOOK + "#topics-kv")
    expect(card).to_be_visible()
    page.locator("#k-pin").click()
    expect(page.locator("#k-pinned-count")).to_have_text("0")
    page.keyboard.press("Escape")
    page.goto(BOOK + "#topics-swa")
    page.locator('#k-links a[href="#deepinfer-lab3900"]').click()
    expect(page.locator("#deepinfer-lab3900")).to_be_in_viewport()
    page.goto(BOOK + "#topics-mask")
    page.locator('#k-links a[href="#qwen-task3"]').click()
    expect(page.locator("#qwen-task3 > summary")).to_be_in_viewport()
    expect(page.locator("#qwen-task3 > .knowledge")).to_be_visible()
    page.goto(BOOK + "#topics-lora")
    page.locator("#k-resources summary").click()
    material = page.locator("#k-resource-items a").first
    dest = material.get_attribute("href")
    material.click()
    expect(page.locator(dest)).to_be_in_viewport()


def check_label_search(page: Page):
    page.set_viewport_size({"width": 320, "height": 760})
    page.goto(BOOK + "#home")
    page.locator('#home .route-keywords [data-concept="kv"]').first.click()
    expect(page.locator("#k-title")).to_have_text("KV Cache")
    page.keyboard.press("Escape")
    page.locator('#home .topic[data-week="09"] .topic-name b').click()
    expect(page.locator("#w09")).to_be_visible()
    page.goto(BOOK + "#videos")
    page.locator("#video-concept").select_option("kv")
    rows = page.locator(".vids tr[data-video-row]:visible")
    assert rows.count() >= 2
    page.locator("#video-week").select_option("w01")
    expect(page.locator("#no-videos")).to_be_visible()
    page.locator("#clear-videos").click()
    expect(rows).to_have_count(36)
    rows.first.locator("a[data-concept]").first.click()
    expect(page.locator("#k-title")).to_have_text("下一词预测")
    page.locator('#k-links a[href="#w01-v1"]').click()
    expect(page.locator("#w01-v1 .video-link")).to_be_in_viewport()
    page.locator("#search").click()
    expect(page.locator('#matches a[href="#topics"]')).to_be_visible()
    page.locator("#query").fill("LoRA")
    page.keyboard.press("Enter")
    expect(page.locator("#k-title")).to_have_text("LoRA")
    expect(page.locator("#recall-card")).to_be_visible()
    page.locator('#k-links a[href="#qwen-3"]').click()
    expect(page.locator("#qwen-3")).to_be_in_viewport()
    page.locator("#qwen-3 + .knowledge .k-domain").click()
    expect(page.locator('[data-domain-filter="post"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    expect(page.locator(".k-section:visible")).to_have_count(1)
    page.locator("#k-clear").click()
    page.locator("#k-find").fill("不存在的术语")
    expect(page.locator("#k-empty")).to_be_visible()
    page.locator("#k-clear").click()
    page.locator("#theme").click()
    for term in ["lora", "rloo", "kv", "error", "intensity", "control"]:
        page.locator(f"#topics-{term}").click()
        expect(page.locator("#recall-card")).to_be_visible()
        page.locator("#k-reveal summary").click()
        assert page.locator("#recall-card").evaluate("el=>el.scrollWidth<=el.clientWidth+1"), (
            term
        )
        page.keyboard.press("Escape")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
