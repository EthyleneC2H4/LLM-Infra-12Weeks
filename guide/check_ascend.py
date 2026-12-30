"""Exercise the public and offline Ascend paths without using a learner's saved progress."""

import json
from pathlib import Path

from playwright.sync_api import Page, expect

ROOT = Path(__file__).resolve().parents[1]
BOOK = (ROOT / "index.html").as_uri()


def check_ascend_role(page: Page):
    page.set_viewport_size({"width": 1440, "height": 910})
    page.goto(BOOK + "#home")
    page.locator("#plan-ascend").click()
    expect(page.locator("#as-index")).to_be_visible()
    expect(page.locator("#as-order a")).to_have_count(4)
    expect(page.locator("#as-resume")).to_have_attribute("href", "#ascend-align")
    page.locator('[data-asc-track="training"]').click()
    expect(page.locator("#as-order a")).to_have_count(3)
    page.locator("#as-resume").click()
    expect(page.locator("#ascend-align")).to_be_in_viewport()
    panel = page.locator('[data-asc-unit="align"]')
    panel.locator('[data-asc-case="1"]').focus()
    page.keyboard.press("ArrowRight")
    expect(panel.locator('[data-asc-result="2"]')).to_be_visible()
    page.reload()
    expect(panel.locator('[data-asc-case="2"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    panel.locator(".as-raw:visible").click()
    expect(page.locator("#previewname")).to_have_text("examples/ascend/cases.json")
    expect(page.locator("#previewbody mark")).to_contain_text('"logits"')
    page.keyboard.press("Escape")
    panel.locator("[data-write]").click()
    page.locator("#quick-text").fill("先核对标签与掩码")
    page.locator("#task-solution summary").click()
    expect(page.locator("#task-solution")).to_contain_text("掩码")
    page.keyboard.press("Escape")
    panel.locator("[data-asc-check]").check()
    expect(panel.locator("[data-asc-next]")).to_have_attribute("href", "#ascend-train")
    panel.locator("[data-asc-next]").click()
    expect(page.locator("#ascend-train")).to_be_in_viewport()
    page.locator("#as-nav a").click()
    expect(page.locator("#as-resume")).to_have_attribute("href", "#ascend-train")
    expect(page.locator("#as-total")).to_have_text("已完成 1 / 7")
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    with page.expect_download() as saved:
        page.locator("#as-index [data-asc-export]").click()
    report = saved.value.path().read_text(encoding="utf-8")
    assert (
        "先核对标签与掩码" in report
        and "训练与后训练" in report
        and "唯一改动" in report
    )
    page.locator('#as-index a[href="#notebook"]').click()
    expect(page.locator("#notebook")).to_contain_text("先核对标签与掩码")
    with page.expect_download() as result:
        page.locator("#notebook .backup").click()
    backup = json.loads(result.value.path().read_text())
    assert backup["progress"]["ascend"] == {"track": "training", "align": True}
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda d: d.accept())
    page.locator("#backup-file").set_input_files(
        {
            "name": "progress.json",
            "mimeType": "application/json",
            "buffer": json.dumps(backup).encode(),
        }
    )
    expect(page.locator("#notebook")).to_contain_text("先核对标签与掩码")
    page.locator('#nav a[href="#ascend"]').click()
    expect(page.locator("#as-resume")).to_have_attribute("href", "#ascend-train")
    expect(page.locator('[data-asc-track="training"]')).to_have_attribute(
        "aria-pressed", "true"
    )


def check_ascend_measurements(page: Page):
    page.set_viewport_size({"width": 390, "height": 808})
    page.goto(BOOK + "#ascend-measure-2")
    expect(page.locator("#as-goodput")).to_contain_text("620.45")
    page.locator("#as-limit").focus()
    for _ in range(2):
        page.keyboard.press("ArrowLeft")
    expect(page.locator("#as-goodput")).to_contain_text("52.52")
    panel = page.locator('[data-asc-unit="measure"]')
    panel.locator('a[data-line="261"]').click()
    expect(page.locator("#previewbody mark")).to_contain_text("2,64,4,True,3,")
    page.keyboard.press("Escape")
    sample = ROOT / "examples" / "ascend" / "evalscope.json"
    picker = page.locator("#as-report")
    picker.set_input_files(str(sample))
    expect(page.locator("#as-env")).to_contain_text("我的 CPU")
    bad = json.loads(sample.read_text())
    bad["groups"][1]["mean_wait_ms"] = 999
    picker.set_input_files(
        {
            "name": "other.json",
            "mimeType": "application/json",
            "buffer": json.dumps(bad).encode(),
        }
    )
    expect(page.locator("#as-import")).to_contain_text("均值与明细不符")
    expect(page.locator("#as-env")).to_contain_text("我的 CPU")
    assert "mean_wait_ms" not in page.evaluate("JSON.stringify(localStorage)")
    page.locator("#as-reset").click()
    expect(page.locator("#as-env")).to_contain_text("随附 CPU")
    page.locator("#as-select").select_option("reuse")
    expect(page.locator("#as-cost")).to_contain_text("读回少用")
    page.locator("#as-speed").focus()
    page.keyboard.press("ArrowLeft")
    expect(page.locator("#as-cost")).to_contain_text("重算少用")
    page.locator("#as-select").select_option("train")
    expect(page.locator("#as-grid i")).to_have_count(8)
    expect(page.locator("#as-grid-note")).to_contain_text("DP = 8 ÷ 2 ÷ 2 = 2")
    page.locator("#as-tp").select_option("4")
    expect(page.locator("#as-grid-note")).to_contain_text("应累积 8 个微批")
    page.locator("#as-pp").select_option("4")
    expect(page.locator("#as-grid-note")).to_contain_text("超过 8 张")
    page.locator("#as-select").select_option("hardware")
    expect(page.locator("#ascend-hardware")).to_be_in_viewport()
    page.locator("#search").click()
    page.locator("#query").fill("昇腾 双卡 HCCL")
    page.locator('#matches a[href="#ascend-train"]').click()
    expect(page.locator("#ascend-train")).to_be_in_viewport()


def check_ascend_layout(page: Page):
    page.goto(BOOK + "#ascend")
    for width in (320, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        page.locator("#theme").click()
        for name in [
            "align",
            "measure",
            "reuse",
            "split",
            "train",
            "tile",
            "rollout",
            "hardware",
        ]:
            page.evaluate("s=>location.hash='ascend-'+s", name)
            expect(page.locator("#ascend-" + name)).to_be_visible()
            if name != "hardware":
                unit = page.locator('[data-asc-unit="' + name + '"]')
                unit.locator("details").evaluate_all("els=>els.forEach(d=>d.open=true)")
                for number in (1, 2, 3):
                    unit.locator(f'[data-asc-case="{number}"]').click()
                    expect(unit.locator("[data-asc-result]:visible")).to_have_attribute(
                        "data-asc-result", str(number)
                    )
                expect(unit.locator(".knowledge")).to_be_visible()
                assert unit.locator(".as-choices").evaluate(
                    "e=>e.scrollWidth<=e.clientWidth+1"
                )
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                name,
                width,
            )
        page.locator("#as-nav a").click()
        page.locator("#as-index .as-weeks summary").click()
        expect(page.locator('.as-weeks a[href="#w09-C"]')).to_have_count(1)
        page.locator(".as-weeks summary").click()
