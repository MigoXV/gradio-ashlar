"""Exercise a running gallery: poetry run python tests/browser_gallery.py."""
import argparse
import re
from pathlib import Path

from playwright.sync_api import Browser, Page, expect, sync_playwright


def open_tab(page: Page, name: str):
    tab = page.get_by_role("tab", name=name, exact=True)
    if tab.is_visible():
        tab.click()
    else:
        page.locator("#exhibits .overflow-menu > button").click()
        page.locator(".overflow-dropdown").get_by_text(name, exact=True).click()


def check_width(page: Page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def new_page(browser: Browser, url: str, width: int, mode: str):
    page = browser.new_page(viewport={"width": width, "height": 857 if width == 390 else 720},
                            color_scheme=mode, is_mobile=width == 390, has_touch=width == 390)
    page.set_default_timeout(15000)
    page.goto(f"{url}/?__theme={mode}", wait_until="domcontentloaded")
    expect(page.locator("#composer textarea")).to_be_visible(timeout=30000)
    return page


def check_view(browser, url, width, mode, output):
    page = new_page(browser, url, width, mode)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    status = page.locator("#run-status p")
    box = page.locator("#composer textarea")
    expect(status).to_have_text("待输入")
    bg, action = (("rgb(8, 10, 13)", "rgb(159, 196, 226)") if mode == "dark"
                  else ("rgb(248, 247, 242)", "rgb(37, 42, 42)"))
    expect(page.locator(".ashlar-header")).to_have_css("background-color", bg)
    expect(page.locator("#load-recording")).to_have_css("background-color", action)
    expect(page.locator("#load-recording")).to_have_css("color", bg)
    page.locator("#load-recording").click()
    expect(box).to_have_value("读取这段录音的时长与采样率。")
    box.press("Enter")
    expect(status).to_have_text("正在生成")
    expect(page.locator("#messages .bot")).to_be_visible()
    expect(page.locator("#messages .bot")).to_contain_text("首句摘录")
    page.mouse.move(0, 0)
    page.evaluate("window.scrollTo(0,0)")
    sidebar = page.locator(".ashlar-session").bounding_box()
    history = page.locator(".ashlar-history").bounding_box()
    assert sidebar and history
    if width == 390:
        assert sidebar["y"] >= history["y"] + history["height"] - 1
    else:
        assert history["x"] >= sidebar["x"] + sidebar["width"] - 1
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output / f"{mode}-{width}.png"))
    expect(status).to_have_text("已完成", timeout=25000)
    expect(page.locator("#messages")).to_contain_text("16000 Hz")
    long_text = "连续长文本" * 30 + "abcdefghij" * 22
    box.fill(long_text)
    box.press("Enter")
    expect(page.locator("#messages .user-row").last).to_contain_text(long_text)
    expect(status).to_have_text("正在生成")
    page.locator("#composer .stop-button").click()
    expect(status).to_have_text("已停止")
    check_width(page)
    assert page.locator("#messages .user-row").last.evaluate("e=>e.scrollWidth <= e.clientWidth+1")
    open_tab(page, "表单")
    combo = page.locator("#environment input").first
    combo.click()
    choice = page.get_by_role("option", name="室外", exact=True)
    expect(choice).to_be_visible()
    rect = choice.bounding_box()
    assert rect and 0 <= rect["x"] and rect["x"] + rect["width"] <= width + 1
    choice.click()
    expect(combo).to_have_value("室外")
    combo.press("Tab")
    assert page.evaluate("document.activeElement.matches(':focus-visible')")
    open_tab(page, "数据")
    expect(page.locator("#records")).to_contain_text("AV-001")
    if width == 390:
        assert page.locator("#records").evaluate("""root => [...root.querySelectorAll('*')].some(el => {
            if (el.scrollWidth <= el.clientWidth || !['auto','scroll'].includes(getComputedStyle(el).overflowX)) return false;
            el.scrollLeft = 80; return el.scrollLeft > 0;
        })""")
    check_width(page)
    for name, marker in [("图表","#figure img"), ("媒体","video"), ("工作流",".step-number"), ("转写","#transcript .text-column textarea")]:
        open_tab(page, name)
        expect(page.locator(marker).first).to_be_visible(timeout=25000)
        check_width(page)
    editor = page.locator("#transcript .text-column textarea").first
    editor.fill("键盘编辑转写")
    page.get_by_role("button", name="应用转写").click()
    expect(page.locator(".text-column textarea:disabled").first).to_have_value("键盘编辑转写")
    page.locator("#transcript").get_by_role("switch").click()
    expect(page.locator("#transcript .textarea-container textarea")).to_have_value(
        re.compile("键盘编辑转写"))
    page.get_by_role("link", name="白垣" if mode == "dark" else "苍渊").click()
    expect(page.locator(".ashlar-header")).not_to_have_css("background-color", bg)
    assert not errors, errors
    page.context.close()


def check_events(browser, url):
    first = new_page(browser, url, 1280, "light")
    second = new_page(browser, url, 390, "dark")
    first.locator("#composer textarea").fill("生成用于排队的较长回复" * 30)
    first.locator("#composer textarea").press("Enter")
    expect(first.locator("#run-status p")).to_have_text("正在生成")
    second.locator("#fault input").check()
    with second.expect_file_chooser() as chooser:
        second.locator("#composer .upload-button").click()
    chooser.value.set_files(
        {"name": "sample.txt", "mimeType": "text/plain", "buffer": b"ashlar"})
    expect(second.locator("#composer .has-files")).to_be_visible()
    second.locator("#composer textarea").fill("分析附件")
    second.locator("#composer textarea").press("Enter")
    expect(second.locator("#run-status p")).to_have_text("排队中")
    first.locator("#composer .stop-button").click()
    expect(first.locator("#run-status p")).to_have_text("已停止")
    expect(second.locator("#run-status p")).to_have_text("生成失败", timeout=20000)
    expect(second.locator(".toast-body.error").first).to_be_visible()
    second.locator("#retry").click()
    expect(second.locator("#run-status p")).to_have_text("已完成", timeout=20000)
    expect(second.locator("#messages .user-row")).to_have_count(1)
    expect(second.locator("#messages .bot-row")).to_contain_text("6 字节")
    open_tab(first, "媒体")
    with first.expect_download() as dl:
        first.locator("#download-wav").click()
    assert dl.value.suggested_filename.endswith(".wav") and dl.value.failure() is None
    open_tab(first, "工作流")
    first.get_by_role("button", name="分析文本").click()
    expect(first.get_by_role("button", name="返回输入")).to_be_visible()
    for page in (first, second):
        page.context.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:7860")
    parser.add_argument("--output", type=Path, default=Path("build/browser"))
    parser.add_argument("--width", type=int, choices=[390, 1280])
    parser.add_argument("--mode", choices=["dark","light"])
    parser.add_argument("--events-only", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        if not args.events_only:
            for width in ([args.width] if args.width else [1280,390]):
                for mode in ([args.mode] if args.mode else ["light","dark"]):
                    check_view(browser, args.url, width, mode, args.output)
                    print(f"PASS {width} {mode}", flush=True)
        if args.events_only or not (args.width or args.mode):
            check_events(browser, args.url)
            print("PASS queue, cancel, upload, error, retry, download, workflow", flush=True)
        browser.close()
