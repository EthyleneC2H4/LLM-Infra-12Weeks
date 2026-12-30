"""可选的真实浏览器回归测试。使用临时浏览器配置，绝不打开个人周记。"""

import argparse
import json
import re
from pathlib import Path

import check_ascend
import check_deepinfer
import check_frontier
import check_knowledge
import check_location
import check_path
import check_plan
import check_qwen
import check_workbook
from playwright.sync_api import Page, expect, sync_playwright

BOOK = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def show(page: Page, route: str) -> None:
    page.evaluate("route => location.hash = route", route)
    name = route.split("-")[0]
    expect(page.locator(f'article[data-page="{name}"]')).to_be_visible()


def check_layout(page: Page) -> None:
    pages = page.locator("article[data-page]").evaluate_all(
        "nodes => nodes.map(n => n.dataset.page)"
    )
    for width in (1440, 1024, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 820})
        for name in pages:
            show(page, name)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                width,
                name,
            )
    print(f"{len(pages)} 个页面在 5 种宽度下均可阅读")


def check_brand(page: Page) -> None:
    """Check the mark where the sidebar is visible, collapsed or in a drawer."""
    page.goto(BOOK + "#home")
    rail = page.locator(".brand-mark")
    cover = page.locator(".cover-mark")
    page.set_viewport_size({"width": 1280, "height": 880})
    expect(rail).to_be_visible()
    expect(cover).to_be_hidden()
    ink = rail.evaluate("el=>getComputedStyle(el).fill")
    page.locator("#theme").click()
    assert rail.evaluate("el=>getComputedStyle(el).fill") != ink
    page.locator("#collapse").click()
    expect(cover).to_be_visible()
    expect(rail).to_be_hidden()
    page.locator("#collapse").click()
    page.locator("#theme").click()
    for width in (390, 376, 320):
        page.set_viewport_size({"width": width, "height": 800})
        expect(cover).to_be_visible()
        assert cover.locator("use").evaluate("el=>el.getBBox().width>0")
        heading = page.locator("#home h1")
        assert heading.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.locator("#menu").click()
        expect(rail).to_be_visible()
        assert rail.locator("use").evaluate("el=>el.getBBox().width>0")
        assert page.locator(".brand").evaluate(
            "el=>el.getBoundingClientRect().right < document.getElementById('close-nav').getBoundingClientRect().left"
        )
        page.locator(".brand").click()
        expect(page.locator("#home")).to_be_visible()
        expect(rail).to_be_hidden()


def check_keyboard(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 780})
    show(page, "w12")
    page.locator("#menu").focus()
    page.keyboard.press("Enter")
    for _ in range(26):
        assert page.evaluate("!!document.activeElement.closest('#aside')")
        page.keyboard.press("Tab")
    page.keyboard.press("Escape")
    expect(page.locator("#menu")).to_be_focused()
    page.locator('[data-jump="w12D"]').focus()
    page.keyboard.press("Enter")
    expect(page.locator("#w12D")).to_be_focused()
    page.locator("#search").click()
    page.locator("#query").fill("tiled_attention")
    page.keyboard.press("Enter")
    expect(page.locator("#previewname")).to_have_text("labs/systems.py")
    page.keyboard.press("Escape")
    print("目录焦点、课次跳转和源码搜索正常")


def check_walkthrough(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    show(page, "w01-A")
    page.locator("#w01-labels").click()
    expect(page.locator("#labels")).to_be_visible()
    page.locator("#shift-labels").fill("^4082=4082")
    page.locator("#shift-target").fill("=")
    page.locator("#shift-shape").fill("[2,11,13]")
    page.locator("#labels [type=submit]").click()
    expect(page.locator('#labels [aria-invalid="true"]')).to_have_count(3)
    page.locator("#shift-labels").fill("4 0 8 2 = 4 0 8 2 ;")
    page.locator("#shift-target").fill("4")
    page.locator("#shift-shape").fill("2 × 10 × 13")
    page.locator("#labels [type=submit]").click()
    expect(page.locator("#shift-feedback")).to_contain_text("全部正确")
    page.keyboard.press("Escape")
    for selector, marker in [
        ('[data-field="pairs[5]"]', "5 =→4"),
        ('[data-field="future_change_max_abs"]', "future_change_max_abs"),
        ('[href="labs/training.py"]', "def w01("),
        ('[href="labs/tiny.py"]:has-text("切片")', "def targets("),
        ('[href="labs/tiny.py"]:has-text("损失")', "def loss("),
        ('[href="labs/tiny.py"]:has-text("生成")', "def stream("),
    ]:
        page.locator("#begin " + selector).click()
        mark = page.locator("#previewbody mark")
        expect(mark).to_contain_text(marker)
        expect(mark).to_be_in_viewport()
        page.keyboard.press("Escape")
    page.locator("#begin [data-write]").click()
    expect(page.locator("#quick-caption")).to_contain_text("错开一位")
    page.locator("#quick-text").fill("先保留这条原有周记")
    page.keyboard.press("Escape")
    page.locator("#w01-q1").click()
    expect(page.locator("#quick-text")).to_have_value("")
    page.locator("#quick-text").fill("我写下的第一道练习")
    page.locator("#task-answer").click()
    expect(page.locator("#s01-lab")).to_be_focused()
    expect(page.locator("#quick")).not_to_be_visible()
    expect(page.locator("#nprogress")).to_have_text("0 / 48")
    page.go_back()
    expect(page.locator("#w01-q1")).to_be_in_viewport()
    page.locator("#begin [data-write]").click()
    expect(page.locator("#quick-text")).to_have_value("先保留这条原有周记")
    page.keyboard.press("Escape")
    show(page, "w02-C")
    page.locator('#w02 .metric[data-field="train.exact"]').click()
    expect(page.locator("#previewbody mark")).to_contain_text('"exact": 1.0')
    page.locator("#compare-run").click()
    expect(page.locator("#previewname")).to_contain_text("w02-freeze.json")
    expect(page.locator("#previewbody mark")).to_contain_text('"exact": 0.0')
    page.locator("#compare-run").click()
    expect(page.locator("#previewbody mark")).to_contain_text('"exact": 1.0')
    page.keyboard.press("Escape")
    print("标签练习、字段定位、复述、原周记与解析跳转正常")


def check_direct_links(page: Page) -> None:
    page.set_viewport_size({"width": 1180, "height": 840})
    show(page, "videos")
    tasks = page.locator(".vids [data-task]")
    for task in tasks.all():
        task.click()
        expect(page.locator("#quick-title")).to_contain_text(task.inner_text())
        expect(page.locator("#task-answer")).to_be_visible()
        page.keyboard.press("Escape")
    for n in range(1, 13):
        w = f"w{n:02}"
        show(page, f"{w}-C")
        for a in page.locator(f"#{w} .lab-links [data-file], #{w} .metric").all():
            a.click()
            expect(page.locator("#previewname")).to_have_text(a.get_attribute("data-file"))
            expect(page.locator("#previewbody mark")).to_be_in_viewport()
            assert page.evaluate("""() => document.getElementById("previewbody").textContent ===
                JSON.parse(document.getElementById("localdata").textContent).files[
                  document.getElementById("previewname").textContent]""")
            page.keyboard.press("Escape")
        page.locator(f"#{w}-starter").click()
        expect(page.locator("#assignment-name")).to_contain_text("def " + w + "(")
        for scheme in ("vscode", "cursor"):
            href = page.locator(f'#workspace [data-editor="{scheme}"]').get_attribute("href")
            assert href.startswith(scheme + "://file/") and href.endswith(
                "my_lab.py:" + str(n * 5 + 5)
            )
        page.keyboard.press("Escape")
        page.locator(f"#{w} .starter-links [data-file]").click()
        expect(page.locator("#previewbody mark")).to_contain_text(f"if w == {n}:")
        page.keyboard.press("Escape")
    page.locator("#w12-starter").click()
    # An invented starter file, never the student's actual copy.
    sample = "\n\n".join(f"def w{i:02}():\n    pass" for i in range(1, 13))
    page.locator("#starter-file").set_input_files(
        {"name": "my_lab.py", "mimeType": "text/plain", "buffer": sample.encode()}
    )
    expect(page.locator('#workspace [data-editor="vscode"]')).to_have_attribute(
        "href", re.compile(r"my_lab\.py:34$")
    )
    page.keyboard.press("Escape")
    show(page, "s12-lab")
    page.locator('#s12 [href$="cached-raw.csv"]').first.click()
    expect(page.locator("#previewbody mark")).to_contain_text("1,64,4,True,31,")
    expect(page.locator("#previewbody mark")).to_be_in_viewport()
    page.keyboard.press("Escape")
    print("36 道视频题、12 周实验与作业、行号校准和 P95 日志定位正常")


def check_progress(page: Page) -> None:
    page.set_viewport_size({"width": 1220, "height": 840})
    show(page, "w02-A")
    page.locator('[data-page="w02"] [data-stamp]').first.click()
    page.locator("#stamp-time").fill("25:01")
    page.locator("#save-stamp").click()
    expect(page.locator("#stamp-error")).to_be_visible()
    page.locator("#stamp-time").fill("1:02:00")
    page.keyboard.press("Enter")
    page.locator('[data-page="w02"] [data-quick-note]').click()
    page.locator("#quick-text").fill("复盘时固定 batch 后比较梯度")
    page.keyboard.press("Escape")

    # 模拟第二个标签页更新其他课次，检查原记录仍在。
    other = page.context.new_page()
    other.goto(BOOK + "#review")
    other.locator('[data-page="review"] [data-check="w01A"]').check()
    other.close()
    page.reload()
    show(page, "home")
    expect(page.locator("#nprogress")).to_have_text("1 / 48")
    assert page.locator("#startvideo").get_attribute("href").endswith("t=3720s")
    expect(page.locator("#notew02")).to_have_value("复盘时固定 batch 后比较梯度")

    show(page, "notebook")
    with page.expect_download() as download:
        page.locator('[data-page="notebook"] .backup').click()
    backup = download.value.path()
    record = json.loads(backup.read_text(encoding="utf-8"))["progress"]
    assert (
        record["done"]["w01A"] and record["notes"]["w02"] and 3720 in record["stops"].values()
    )
    page.evaluate("localStorage.clear()")
    page.reload()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#backup-file").set_input_files(backup)
    expect(page.locator("#notew02")).to_have_value(record["notes"]["w02"])
    print("视频续播、跨标签页保存与备份恢复正常")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=["chromium", "webkit"], default="chromium")
    parser.add_argument("--executable", help="选填，已有的兼容浏览器可执行文件")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch(
            headless=True, executable_path=args.executable
        )
        context = browser.new_context(
            locale="zh-CN", reduced_motion="reduce", color_scheme="light"
        )
        # WebKit 的系统离线模式也可能阻止 file: 导航。只屏蔽外部请求。
        context.route(re.compile(r"^https?://"), lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(4500)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BOOK)
        check_layout(page)
        # The width sweep exercises hundreds of hash navigations. Run the learner journey in a
        # fresh tab so WebKit's burst limit cannot swallow the next navigation.
        page.close()
        page = context.new_page()
        page.set_default_timeout(4500)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BOOK)
        check_keyboard(page)
        check_walkthrough(page)
        check_direct_links(page)
        check_progress(page)
        context.close()
        for check in (
            check_brand,
            check_ascend.check_ascend_role,
            check_ascend.check_ascend_measurements,
            check_ascend.check_ascend_layout,
            check_workbook.check_figures,
            check_workbook.check_compact_contents,
            check_location.check_relocated,
            check_location.check_served,
            check_location.check_windows_url,
            check_path.check_first_session,
            check_path.check_video_continuity,
            check_path.check_response_isolation,
            check_path.check_next_action,
            check_path.check_comparison,
            check_path.check_gates_and_handoffs,
            check_path.check_assignment_help,
            check_path.check_full_path,
            check_path.check_explanation_and_retry,
            check_path.check_prediction_visible_while_reviewing,
            check_path.check_existing_records,
            check_path.check_help_near_first_run,
            check_path.check_early_stop,
            check_path.check_long_response_controls,
            check_path.check_narrow_observation,
            check_plan.check_weekly_choice,
            check_plan.check_trial_route,
            check_plan.check_controlled_trials,
            check_deepinfer.check_deepinfer,
            check_deepinfer.check_di_stops,
            check_deepinfer.check_di_journey,
            check_deepinfer.check_di_lab,
            check_deepinfer.check_di_editor,
            check_qwen.check_qwen_route,
            check_qwen.check_qwen_results,
            check_knowledge.check_knowledge,
            check_knowledge.check_label_search,
            check_knowledge.check_diagrams,
            check_knowledge.check_figure_records,
            check_knowledge.check_figure_index,
            check_frontier.check_frontier,
            check_frontier.check_paper_links,
            check_frontier.check_paper_prediction,
        ):
            context = browser.new_context(locale="zh-CN", reduced_motion="reduce")
            context.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(4500)
            check(page)
            print(check.__name__, "通过")
            context.close()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
