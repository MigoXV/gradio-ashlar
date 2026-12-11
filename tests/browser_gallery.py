"""Exercise a running gallery: poetry run python tests/browser_gallery.py."""
import argparse
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from playwright.sync_api import Browser, Page, expect, sync_playwright

from gradio_ashlar.catalog import SECTIONS, specimen_links


def open_section(page: Page, name: str):
    url = urlsplit(page.url)
    target = url._replace(path=f"{url.path.rsplit('/', 1)[0]}/{name}", fragment="")
    page.goto(urlunsplit(target), wait_until="domcontentloaded")
    expect(page.locator("#exhibits")).to_be_visible()


def check_width(page: Page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def new_page(browser: Browser, url: str, width: int, mode: str):
    page = browser.new_page(viewport={"width": width, "height": 857 if width == 390 else 720},
                            color_scheme=mode, is_mobile=width == 390, has_touch=width == 390)
    page.set_default_timeout(15000)
    page.goto(f"{url}/conversation?__theme={mode}", wait_until="domcontentloaded")
    expect(page.locator("#composer textarea")).to_be_visible(timeout=30000)
    return page


def check_view(browser, url, width, mode, output):
    page = new_page(browser, url, width, mode)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    status = page.locator("#run-status p")
    box = page.locator("#composer textarea")
    expect(status).to_have_text("待输入")
    exhibits = page.locator("#exhibits").bounding_box()
    assert exhibits
    assert abs(exhibits["x"] - (width - exhibits["x"] - exhibits["width"])) <= 1
    if width >= 1280:
        assert exhibits["width"] >= width - 80
    bg, action = (("rgb(8, 10, 13)", "rgb(159, 196, 226)") if mode == "dark"
                  else ("rgb(248, 247, 242)", "rgb(37, 42, 42)"))
    expect(page.locator(".mi-topbar")).to_have_css("background-color", bg)
    expect(page.locator("#composer .submit-button")).to_have_css("background-color", action)
    expect(page.locator("#composer .submit-button")).to_have_css("color", bg)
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
    open_section(page, "forms")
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
    open_section(page, "data")
    expect(page.locator("#records")).to_contain_text("AV-001")
    if width == 390:
        assert page.locator("#records").evaluate("""root => [...root.querySelectorAll('*')].some(el => {
            if (el.scrollWidth <= el.clientWidth || !['auto','scroll'].includes(getComputedStyle(el).overflowX)) return false;
            el.scrollLeft = 80; return el.scrollLeft > 0;
        })""")
    check_width(page)
    for name, marker in [("charts", "#figure img"), ("media", "video"), ("layout", ".step-number"), ("conversation", "#transcript .text-column textarea")]:
        open_section(page, name)
        expect(page.locator(marker).first).to_be_visible(timeout=25000)
        check_width(page)
    editor = page.locator("#transcript .text-column textarea").first
    editor.fill("键盘编辑转写")
    page.get_by_role("button", name="应用转写").click()
    expect(page.locator(".text-column textarea:disabled").first).to_have_value("键盘编辑转写")
    page.locator("#transcript").get_by_role("switch").click()
    expect(page.locator("#transcript .textarea-container textarea")).to_have_value(
        re.compile("键盘编辑转写"))
    theme = page.get_by_role("button", name=re.compile("主题偏好"))
    theme.focus()
    theme.press("Enter")
    if mode == "dark":
        expect(theme).to_have_accessible_name(re.compile("跟随系统"))
        assert "__theme" not in page.url
        page.emulate_media(color_scheme="light")
        expect(page.locator(".mi-topbar")).not_to_have_css("background-color", bg)
        expect(page.locator("#composer .submit-button")).to_have_css("background-color", "rgb(37, 42, 42)")
        theme.press("Enter")
        expect(page).to_have_url(re.compile(r"__theme=light"))
    else:
        expect(page).to_have_url(re.compile(r"__theme=dark"))
        expect(page.locator(".mi-topbar")).not_to_have_css("background-color", bg)
    assert not errors, errors
    page.context.close()


def check_scroll_chrome(page):
    violations = page.evaluate("""async () => {
        await document.fonts.ready;
        const selectors = '.block.ashlar-title, .block[id^="gr-"]:has(.md h2), ' +
            '.workflow-app-body .block:has(.prose h1)';
        const headings = [...document.querySelectorAll(selectors)]
            .filter(el => el.getClientRects().length && getComputedStyle(el).overflowY !== 'visible');
        const elements = [document.documentElement, ...document.querySelectorAll('.gradio-container *')];
        const scrollbars = elements.filter(el => el instanceof HTMLElement && el.clientHeight &&
            el.clientWidth && ['auto', 'scroll'].some(value => {
                const style = getComputedStyle(el);
                return style.scrollbarWidth === 'auto' &&
                    ((style.overflowY === value && el.scrollHeight > el.clientHeight) ||
                     (style.overflowX === value && el.scrollWidth > el.clientWidth));
            }));
        const numbers = [...document.querySelectorAll('.gradio-container input[type=number]')]
            .filter(el => el.getClientRects().length && getComputedStyle(el).appearance !== 'textfield');
        return [...headings, ...scrollbars, ...numbers].map(el => el.id || String(el.className));
    }""")
    assert not violations, (page.url, violations)


def capture_audit(page, output, name):
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=output / f"{name}.png", full_page=True)


def check_catalog(browser, url, width, mode, output):
    page = browser.new_page(viewport={"width": width, "height": 850}, color_scheme=mode,
                            is_mobile=width == 390, has_touch=width == 390,
                            device_scale_factor=2 if width == 1550 else 1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{url}/?__theme={mode}", wait_until="domcontentloaded")
    audit = output / "scroll-audit" / f"{width}-{mode}"
    search = page.get_by_role("searchbox", name="搜索组件")
    expect(search).to_be_visible()
    check_scroll_chrome(page)
    capture_audit(page, audit, "home")
    expect(page.locator("[data-results]")).to_be_hidden()
    background = page.locator(".mi-topbar").evaluate("(element) => getComputedStyle(element).backgroundColor")
    expect(page.locator(".ashlar-category").first).to_have_css("background-color", background)
    expect(page.locator(".ashlar-category").first).to_have_css("border-top-width", "1px")
    expect(page.locator("[data-categories] a")).to_have_count(len(SECTIONS))
    page.locator("[data-categories] a[href*='/conversation']").click()
    expect(page.locator("#messages")).to_be_visible()
    page.goto(f"{url}/?__theme={mode}", wait_until="domcontentloaded")
    links = list(specimen_links())
    expect(page.locator(".ashlar-catalog li a")).to_have_count(len(links))
    search.fill("不存在的组件")
    expect(page.get_by_role("status").get_by_text("没有匹配的组件。")).to_be_visible()
    search.fill("dAtAfRaMe")
    page.get_by_role("link", name="Dataframe", exact=True).click()
    expect(page).to_have_url(re.compile(rf"/data\?__theme={mode}#gr-dataframe"))
    expect(page.locator("#gr-dataframe")).to_be_in_viewport()

    for section in SECTIONS:
        open_section(page, section)
        for anchor in {target.split("#")[1] for path, _, _, target in links if path == section}:
            expect(page.locator(f"#{anchor}")).to_be_visible()
        if section == "charts":
            expect(page.locator("#figure img")).to_be_visible()
            expect(page.locator("#exhibits svg.marks")).to_have_count(4)
        check_width(page)
        check_scroll_chrome(page)
        capture_audit(page, audit, section)
        if section == "forms":
            number = page.get_by_role("spinbutton", name="片段数")
            number.press("ArrowUp")
            expect(number).to_have_value("3")
            dropdown = page.locator("#environment input").first
            dropdown.click()
            expect(page.get_by_role("option", name="室外", exact=True)).to_be_visible()
            check_scroll_chrome(page)
            capture_audit(page, audit, "dropdown-open")
            dropdown.press("Escape")
            page.locator("#sample-date .calendar").click()
            expect(page.get_by_role("button", name="Done")).to_be_in_viewport()
            check_scroll_chrome(page)
            capture_audit(page, audit, "date-picker")
        if section == "data" and width == 390:
            assert page.locator("#records").evaluate("""root => [...root.querySelectorAll('*')].some(el => {
                if (el.scrollWidth <= el.clientWidth || !['auto','scroll'].includes(getComputedStyle(el).overflowX)) return false;
                el.scrollLeft = 80; return el.scrollLeft > 0;
            })""")
        if section == "layout":
            page.get_by_text("展开采样详情", exact=True).click()
            expect(page.get_by_text("采样率 16000 Hz · 单声道")).to_be_visible()
            check_scroll_chrome(page)
            capture_audit(page, audit, "accordion-open")
        if section == "feedback":
            page.get_by_role("button", name="运行进度示例").click()
            progress = page.locator(".progress-bar-wrap:visible")
            expect(progress).to_have_css("border-radius", "999px")
            expect(progress.locator(".progress-bar")).to_have_css("border-radius", "999px")
            expect(progress.locator(".progress-bar")).not_to_have_css("width", "0px")
            check_scroll_chrome(page)
            capture_audit(page, audit, "feedback-running")
            expect(page.get_by_role("textbox", name="运行结果")).to_have_value("已完成")
            check_scroll_chrome(page)
            capture_audit(page, audit, "feedback-complete")

    open_section(page, "workflow")
    run = page.get_by_role("button", name="Run", exact=True)
    expect(run).to_be_visible()
    workflow_toggle = page.get_by_role("button", name="Workflow", exact=True)
    if workflow_toggle.is_visible():
        page.locator("textarea").first.fill("one    two")
        run.click()
        expect(page.locator("input[type=number]").first).to_have_value("7")
        workflow_toggle.click()
    else:
        run.click()
        expect(page.get_by_text("Workflow complete", exact=True)).to_be_visible()
        expect(page.get_by_text("17", exact=True).first).to_be_visible()
    expect(page.get_by_text("合并空白", exact=True).first).to_be_visible()
    check_scroll_chrome(page)
    capture_audit(page, audit, "workflow-canvas")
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
    open_section(first, "media")
    with first.expect_download() as dl:
        first.locator("#download-wav").click()
    assert dl.value.suggested_filename.endswith(".wav") and dl.value.failure() is None
    open_section(first, "layout")
    first.get_by_role("button", name="Toggle Sidebar").click()
    expect(first.locator("#sample-sidebar")).to_be_visible()
    first.get_by_role("button", name="分析文本").click()
    expect(first.get_by_role("button", name="返回输入")).to_be_visible()
    open_section(second, "feedback")
    expect(second.locator("#login-preview")).to_be_disabled()
    expect(second.locator("#duplicate-preview")).to_be_disabled()
    second.get_by_role("button", name="增加计数").click()
    expect(second.get_by_role("spinbutton", name="会话计数")).to_have_value("1")
    expect(second.get_by_role("spinbutton", name="浏览器计数")).to_have_value("1")
    second.get_by_role("button", name="启动计时").click()
    expect(second.get_by_role("spinbutton", name="定时计数")).not_to_have_value("0")
    second.get_by_role("button", name="停止计时").click()
    for page in (first, second):
        page.context.close()


def check_theme_only(browser):
    import gradio as gr
    from gradio_ashlar import Ashlar

    with gr.Blocks(analytics_enabled=False) as demo:
        with gr.Tabs():
            with gr.Tab("Fields"):
                gr.Checkbox(True, label="Check", interactive=True)
                gr.CheckboxGroup(["A", "B"], value=["A"], interactive=True)
                gr.Radio(["C", "D"], value="C", interactive=True)
                gr.DateTime(include_time=False, interactive=True)
                gr.Number(2, label="Count", interactive=True)
            with gr.Tab("Other"):
                gr.Markdown("Other content")
    _, url, _ = demo.launch(theme=Ashlar(), prevent_thread_lock=True, quiet=True)
    try:
        for mode, fill, ink in (
            ("light", "rgb(99, 119, 116)", "rgb(37, 42, 42)"),
            ("dark", "rgb(96, 125, 153)", "rgb(231, 238, 244)"),
        ):
            page = browser.new_page()
            try:
                page.goto(f"{url}?__theme={mode}")
                tab = page.get_by_role("tab", name="Fields")
                expect(tab).to_have_css("border-bottom-color", ink)
                expect(tab).to_have_css("min-height", "36px")
                checked = page.locator("input:is([type=checkbox], [type=radio]):checked")
                expect(checked).to_have_count(3)
                for field in checked.all():
                    expect(field).to_have_css("background-color", fill)
                number = page.get_by_role("spinbutton", name="Count")
                expect(number).to_have_css("appearance", "textfield")
                number.press("ArrowUp")
                expect(number).to_have_value("3")
                page.locator(".timebox input").focus()
                expect(page.locator(".timebox")).to_have_css("outline-width", "2px")
                page.locator(".timebox .calendar").click()
                expect(page.get_by_role("button", name="Done")).to_be_in_viewport(ratio=1)
                page.get_by_role("button", name="Done").click()
                page.get_by_role("tab", name="Other").click()
                expect(page.get_by_text("Other content")).to_be_visible()
            finally:
                page.context.close()
    finally:
        demo.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:7860")
    parser.add_argument("--output", type=Path, default=Path("build/browser"))
    parser.add_argument("--width", type=int, choices=[390, 1280, 1550, 1920])
    parser.add_argument("--mode", choices=["dark","light"])
    parser.add_argument("--theme-only", action="store_true")
    parser.add_argument("--events-only", action="store_true")
    parser.add_argument("--catalog-only", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader", "--disable-features=OverlayScrollbar"])
        if args.theme_only:
            check_theme_only(browser)
            print("PASS native Gradio controls using only theme=Ashlar()", flush=True)
        if not (args.events_only or args.theme_only):
            for width in ([args.width] if args.width else [1280, 1920, 390]):
                for mode in ([args.mode] if args.mode else ["light","dark"]):
                    check_catalog(browser, args.url, width, mode, args.output)
                    if not args.catalog_only:
                        check_view(browser, args.url, width, mode, args.output)
                    print(f"PASS {width} {mode}", flush=True)
        if args.events_only or not (args.width or args.mode or args.catalog_only or args.theme_only):
            check_events(browser, args.url)
            print("PASS queue, cancel, upload, error, retry, download, workflow", flush=True)
        browser.close()
