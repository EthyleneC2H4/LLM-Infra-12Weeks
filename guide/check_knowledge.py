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


def check_diagrams(page: Page):
    """Exercise both states of every drawing, then check keyboard zoom and navigation."""
    page.set_viewport_size({"width": 390, "height": 840})
    page.goto(BOOK + "#topics")
    count = page.locator("#topics .k-item").count()
    assert count == 84
    page.evaluate("""()=>{
      window.artChecks=[];
      const close=document.querySelector('#recall-card [data-close]');
      const box=document.querySelector('#k-figure');
      const reveal=document.querySelector('#k-reveal');
      for(const item of document.querySelectorAll('#topics .k-item')){
        item.click();
        const svg=box.querySelector('svg');
        if(!svg)throw Error('no SVG for '+item.dataset.concept);
        const label=svg.getAttribute('aria-label');
        if(reveal.open || !svg.querySelector('.kd-before').getClientRects().length ||
            svg.querySelector('.kd-after').getClientRects().length)
          throw Error('answer visible before reveal '+item.dataset.concept);
        reveal.querySelector('summary').click();
        if(!reveal.open || svg.querySelector('.kd-before').getClientRects().length ||
            !svg.querySelector('.kd-after').getClientRects().length)
          throw Error('diagram did not reveal '+item.dataset.concept);
        window.artChecks.push([item.dataset.concept,box.scrollWidth<=box.clientWidth+1,label]);
        close.click();
      }
    }""")
    checks = page.evaluate("window.artChecks")
    assert len(checks) == len({r[0] for r in checks}) == count
    assert all(ok and label for _, ok, label in checks)
    card = page.locator("#recall-card")
    for width, concept in ((1280, "lora"), (320, "kv"), (390, "p95")):
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(BOOK + "#topics-" + concept)
        pic = page.locator("#k-figure svg")
        expect(pic).to_be_visible()
        before = pic.get_attribute("aria-label")
        initial = pic.bounding_box()["width"]
        expect(page.locator("#k-answer")).to_be_hidden()
        page.locator("#k-reveal summary").click()
        expect(pic).to_have_attribute("aria-label", pic.get_attribute("data-answer-label"))
        assert pic.get_attribute("aria-label") != before
        page.locator("#k-zoom").press("Enter")
        expect(page.locator("#k-zoom")).to_have_attribute("aria-pressed", "true")
        assert pic.bounding_box()["width"] > initial
        assert card.evaluate("d=>d.scrollWidth<=d.clientWidth+1")
        if width <= 390:
            expect(page.locator("#k-pan")).to_be_visible()
            page.locator("#k-figure").press("End")
            page.wait_for_function("document.querySelector('#k-figure').scrollLeft>0")
        page.keyboard.press("Escape")
        expect(card).to_be_visible()
        expect(page.locator("#k-zoom")).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#k-answer")).to_be_visible()
        page.locator("#k-reveal summary").press("Enter")
        expect(pic).to_have_attribute("aria-label", before)
        page.keyboard.press("Escape")
        expect(card).to_be_hidden()
        if width == 1280:
            page.locator("#theme").click()


def check_figure_records(page: Page):
    """Open each record at its exact line, then resume the revealed card."""
    page.set_viewport_size({"width": 390, "height": 812})
    page.goto(BOOK + "#topics")
    sources = page.evaluate("""() => {
       const {concepts,files}=JSON.parse(document.getElementById("localdata").textContent);
       return Object.entries(concepts).filter(([,c])=>c.evidence.length).map(([key,c])=>[
           key,c.evidence.map(r=>({...r,target:files[r.path].split("\\n")[r.line-1].trim()}))
       ]);
    }""")
    assert len(sources) >= 30
    for key, refs in sources:
        page.goto(BOOK + "#topics-" + key)
        expect(page.locator("#k-evidence")).to_be_hidden()
        page.locator("#k-reveal summary").click()
        expect(page.locator("#k-evidence button")).to_have_count(len(refs))
        for i, ref in enumerate(refs):
            trigger = page.locator("#k-evidence button").nth(i)
            expect(trigger).to_have_text(ref["label"])
            trigger.click()
            expect(page.locator("#previewname")).to_have_text(ref["path"])
            expect(page.locator("#previewbody mark")).to_have_text(ref["target"])
            expect(page.locator("#previewbody mark")).to_be_in_viewport()
            page.keyboard.press("Escape")
            expect(page.locator("#preview")).to_be_hidden()
            expect(page.locator("#k-figure .kd-after")).to_be_visible()
            expect(page.locator("#k-answer")).to_be_visible()
        page.keyboard.press("Escape")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")


def check_figure_index(page: Page):
    """Previews preserve filters and never expose the answer layer."""
    page.goto(BOOK + "#topics")
    toggle = page.locator("#k-previews")
    expect(toggle).to_have_attribute("aria-pressed", "false")
    expect(page.locator(".k-item .kd")).to_have_count(0)
    toggle.click()
    expect(page.locator(".k-item .kd")).to_have_count(84)
    expect(page.locator(".k-item .kd-after")).to_have_count(0)
    page.locator('[data-domain-filter="inference"]').click()
    expect(page.locator(".k-item:visible .kd")).to_have_count(11)
    page.locator("#k-find").fill("KV Cache")
    expect(page.locator(".k-item:visible .kd")).to_have_count(1)
    page.locator("#topics-kv .kd").click()
    expect(page.locator("#k-title")).to_have_text("KV Cache")
    page.locator("#k-reveal summary").click()
    expect(page.locator("#k-figure .kd-after")).to_be_visible()
    page.locator("#k-pin").click()
    page.keyboard.press("Escape")
    page.locator("#k-clear").click()
    page.locator("#k-only").click()
    expect(page.locator(".k-item:visible .kd")).to_have_count(1)
    toggle.click()
    expect(page.locator(".k-item .kd")).to_have_count(0)
    expect(page.locator("#k-only")).to_have_attribute("aria-pressed", "true")
    page.set_viewport_size({"width": 320, "height": 755})
    page.goto(BOOK + "#topics-figures")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#topics h1")).to_be_in_viewport()
    expect(page.locator("#k-find")).to_be_in_viewport()
    expect(page.locator(".k-item:visible .kd")).to_have_count(84)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator("#topics-pp .kd").click()
    expect(page.locator("#k-figure .kd-before")).to_be_visible()
    expect(page.locator("#k-answer")).to_be_hidden()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
