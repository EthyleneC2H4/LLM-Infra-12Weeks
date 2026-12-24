"""可选的真实浏览器回归测试。使用临时浏览器配置，绝不打开个人周记。"""

import argparse
import json
import re
from pathlib import Path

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
        check_keyboard(page)
        check_progress(page)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
