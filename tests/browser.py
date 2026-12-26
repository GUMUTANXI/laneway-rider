"""Acceptance on an isolated local fixture. No external endpoints or microphone."""

import argparse
import json
import os
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

PORT = int(os.getenv("LANE_PORT", "8192"))
BASE = f"http://127.0.0.1:{PORT}"
URL = BASE + "/?source_channel=river-poster"
IDENTITY = "本服务由 AI 提供 · 可随时转人工"
ANSWERS = ["小青桔", "1997-10", "栖河街道", "兼职", "不确定", "三天内", "第一次做"]
LAYOUT = """()=> {
 const w=window.innerWidth
 const banner=document.querySelector('#identity')
 const b=banner.getBoundingClientRect()
 const checks=Array.from(document.querySelectorAll('main, .app, #identity, .hero, .facts, .entry, button, .bubble, .policy, .sheet, .padded, .ticket, .progress, .station, .chat, .composer, .feed'))
 return {
  w, label:banner.innerText.trim(), top:b.top, bottom:b.bottom, height:window.innerHeight,
  font:parseFloat(getComputedStyle(document.documentElement).fontSize),
  full:document.documentElement.scrollWidth,
  overflow:checks.filter(e=>{
    const r=e.getBoundingClientRect()
    return r.left < -1 || r.right>w+1 || e.scrollWidth>e.clientWidth+2
  }).map(e=>[e.tagName,e.className,e.scrollWidth-e.clientWidth])
 }
}"""


class Phone:
    def __init__(
        self, browser, width=390, height=844, scale=100, folder=None, events=None, voice="none"
    ):
        self.browser = browser
        self.ctx = browser.new_context(
            viewport=dict(width=width, height=height),
            device_scale_factor=1,
            is_mobile=True,
            has_touch=True,
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            accept_downloads=True,
        )
        self.page = self.ctx.new_page()
        self.width = width
        self.scale = scale
        self.folder = folder
        self.requests = []
        self.errors = []
        self.pages = []
        self.events = events if events is not None else []
        t = self.page
        t.set_default_timeout(12500)
        t.on("pageerror", lambda e: self.errors.append(type(e).__name__))
        t.on("request", lambda r: self.requests.append((r.method, r.url, r.post_data)))
        t.add_init_script(
            f"""document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')"""
        )
        if voice == "unavailable":
            t.add_init_script("Object.defineProperty(window,'SpeechRecognition',{value:class {}})")
        elif voice == "fixture":
            t.add_init_script("""class Fixture {
     static async available(opts){return opts.processLocally?'available':'unavailable'}
     get processLocally(){return this.onDevice}
     set processLocally(z){this.onDevice=z}
     start(){if(!this.onDevice)throw Error('Unexpected cloud request')
      this.onresult({results:[[{transcript:'小青桔。'}]]});this.onend()}
     abort(){}
    }
    Object.defineProperty(window,'SpeechRecognition',{value:Fixture})""")
        t.goto(URL)
        self.see("intro")
        t.wait_for_selector("main[aria-busy=false]")

    def close(self):
        try:
            assert not self.errors, self.errors
            assert all(urlsplit(q[1]).netloc == urlsplit(BASE).netloc for q in self.requests)
        finally:
            self.ctx.close()

    def click(self, label):
        self.page.get_by_role("button", name=label, exact=True).click()

    def see(self, name, shot=None):
        t = self.page
        t.wait_for_selector('[data-screen="' + name + '"]')
        t.evaluate("()=>document.fonts.ready")
        t.wait_for_function(
            "n=>parseFloat(getComputedStyle(document.documentElement).fontSize)===n",
            arg=16 * self.scale / 100,
        )
        report = t.evaluate(LAYOUT)
        assert report["w"] == self.width and report["full"] == self.width, (name, report)
        assert (
            report["label"] == IDENTITY
            and 0 <= report["top"] < report["bottom"] <= report["height"]
        ), (name, report)
        assert not report["overflow"], (name, self.width, self.scale, report["overflow"])
        self.pages.append(name)
        if shot and self.folder:
            t.screenshot(
                path=self.folder / f"{shot}-{self.width}-{self.scale}.png", animations="disabled"
            )

    def back(self):
        self.click("返回上一步")

    def enter(self):
        t = self.page
        t.locator("input[type=checkbox]").check()
        t.get_by_test_id("start").click()
        self.see("chat")
        self.progress(0)
        starts = [
            json.loads(b)
            for m, u, b in self.requests
            if m == "POST" and u.endswith("/agent/sessions")
        ]
        assert (
            len(starts) == 1
            and starts[0]["accepted"]
            and starts[0]["source_channel"] == "river-poster"
        )
        assert (
            datetime.fromisoformat(starts[0]["consent_at"]).tzinfo is not None
            and starts[0]["consent_version"] == "2026.12-demo.1"
        )

    def progress(self, n):
        self.page.get_by_text(f"{n}/7", exact=True).wait_for()
        self.page.wait_for_selector("main[aria-busy=false]")

    def fill(self, begin=0, end=7):
        for i in range(begin, end):
            self.click(ANSWERS[i])
            self.progress(i + 1)
            self.see("chat", "chat" if i == 3 else None)

    def wipe(self):
        t = self.page
        self.click("我的资料")
        self.see("profile")
        self.click("撤回授权并删除")
        self.see("erase")
        self.click("确认撤回并删除")
        self.see("cleared")
        self.clean()
        t.reload()
        t.wait_for_selector("main[aria-busy=false]")
        self.see("intro")
        assert not t.locator("input[type=checkbox]").is_checked()

    def clean(self):
        assert self.ctx.cookies() == []
        assert self.page.evaluate("()=>localStorage.length+sessionStorage.length") == 0
        assert not self.page.evaluate("async()=>('caches'in window?await caches.keys():[])")
        assert self.ctx.request.get(BASE + "/api/v1/me").status == 401

    def choose(self, slot):
        t = self.page
        t.locator('[data-slot="' + slot + '"]').click()
        t.get_by_test_id("confirm-site").click()
        self.see("review")
        t.get_by_test_id("book").click()
        t.wait_for_selector(".ticketGroup button:enabled")
        self.see("result", "ticket" if slot == "1-0" else None)

    def flow(self):
        t = self.page
        self.see("intro", "consent")
        self.enter()
        self.fill()
        self.click("问政策")
        self.see("faq")
        self.click("没车可以报名吗？")
        t.wait_for_selector(".policy")
        self.see("chat")
        card = t.locator(".policy").inner_text()
        assert all(x in card for x in ("电动车", "演示版 2.1", "第 2 条", "仅供流程演示")), card
        t.get_by_test_id("find").click()
        t.wait_for_selector(".station")
        self.see("stations", "stations")
        assert t.locator(".station").count() == 3
        self.choose("1-0")
        self.click("导航")
        self.see("directions")
        self.click("返回凭证")
        self.click("拨站长虚拟号")
        self.see("stationPhone")
        self.click("拨打虚拟号（模拟）")
        t.get_by_text("已接通模拟专线").wait_for()
        self.click("挂断")
        self.click("返回")
        self.click("改约")
        self.see("stations")
        assert t.locator('[data-slot="1-0"]').is_disabled()
        self.choose("2-1")
        assert t.locator(".ticket h1").inner_text() == "白塔南站"
        self.click("取消预约")
        self.see("cancel")
        self.click("确认取消预约")
        self.see("chat")
        self.progress(7)
        self.click("我的资料")
        self.see("profile")
        t.locator(".editable").filter(has_text="意向区域").click()
        self.see("edit")
        self.click("云港街道")
        self.click("保存更正")
        self.see("profile")
        t.locator(".editable").filter(has_text="云港街道").wait_for()
        with t.expect_download() as download:
            self.click("下载信息副本")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "copy.json"
            download.value.save_as(path)
            copy = json.loads(path.read_bytes())
            assert (
                copy["candidate"]["source_channel"] == "river-poster"
                and copy["candidate"]["area_text"] == "云港街道"
                and not copy["booking"]
                and len(copy["completed_fields"]) == 7
            )
            assert "session_id" not in copy and "credential" not in copy
        self.click("联系人工")
        self.see("help")
        self.click("确认转人工")
        self.see("handoff")
        self.click("回到报名助手")
        self.see("chat")
        self.progress(7)
        self.wipe()
        print("flow", self.width, self.scale, len(self.pages), "screen checks", flush=True)

    def refusal(self):
        t = self.page
        assert t.get_by_test_id("start").is_disabled()
        self.click("不同意，改用电话咨询")
        self.see("phone")
        self.click("拨打虚拟号（模拟）")
        t.get_by_text("已接通模拟专线").wait_for()
        self.click("挂断")
        self.click("返回")
        self.see("intro")
        assert not [x for x in self.requests if x[0] == "POST"]
        assert not self.ctx.cookies()
        print("refusal: local simulated call, zero POSTs")

    def recovery(self):
        self.enter()
        self.fill(end=3)
        t = self.page
        self.ctx.set_offline(True)
        t.get_by_text("已离线", exact=False).wait_for()
        start = time.monotonic()
        self.click("兼职")
        t.get_by_text("联网后重试", exact=False).wait_for()
        self.progress(3)
        t.wait_for_timeout(10_100)
        self.ctx.set_offline(False)
        self.progress(4)
        elapsed = time.monotonic() - start
        assert elapsed >= 10
        t.reload()
        self.see("chat")
        self.progress(4)
        assert t.get_by_text("兼职", exact=True).count() == 1
        self.click("我的资料")
        self.see("profile")
        assert "兼职" in t.locator(".details").inner_text()
        second = self.ctx.new_page()
        second.goto(URL)
        second.wait_for_selector("[data-screen=chat]")
        self.back()
        self.wipe()
        second.wait_for_selector("[data-screen=cleared]")
        assert "小青桔" not in second.locator("body").inner_text()
        print("offline %.2fs, 3/7 to 4/7, reloaded 4/7, two tabs erased" % elapsed)

    def minor(self):
        t = self.page
        self.enter()
        self.fill(end=1)
        t.get_by_label("输入回复").fill(str(datetime.now(timezone.utc).year - 14) + "-05")
        self.click("发送")
        self.see("minor")
        assert t.get_by_text("未满", exact=False).is_visible()
        self.click("清除会话并退出")
        self.see("cleared")
        self.clean()
        print("end_minor and exit")

    def unavailable(self):
        self.enter()
        self.click("本机语音输入")
        t = self.page
        t.get_by_text("本机语音暂不可用", exact=False).wait_for()
        t.get_by_label("输入回复").fill("小青桔")
        self.click("发送")
        self.progress(1)
        self.wipe()
        print("voice unavailable, typed fallback")

    def dictation(self):
        self.enter()
        self.click("本机语音输入")
        t = self.page
        t.get_by_text("本机转写完成", exact=False).wait_for()
        self.progress(0)
        assert t.get_by_label("输入回复").input_value() == "小青桔"
        self.click("发送")
        self.progress(1)
        self.wipe()
        print("simulated on-device result stays a draft until Send")

    def lost_ack(self):
        self.enter()
        ids = []

        def fetch_then_drop(route):
            ids.append(route.request.headers.get("idempotency-key"))
            if len(ids) == 1:
                assert route.fetch().status == 200
                route.abort()
            else:
                route.continue_()

        self.page.route("**/messages", fetch_then_drop)
        self.click("小青桔")
        self.progress(1)
        assert len(ids) == 2 and ids[0] and ids[0] == ids[1]
        assert self.page.locator(".line.rider").count() == 1
        self.wipe()
        print("lost acknowledgement retried with one committed answer")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screens", type=Path, help="Optional directory for local PNG evidence")
    parser.add_argument("--engine", choices=["chromium", "webkit"], default="chromium")
    parser.add_argument(
        "--quick", action="store_true", help="Only one viewport, no additional edge cases"
    )
    args = parser.parse_args()
    folder = args.screens
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        engine = getattr(pw, args.engine)
        path = os.getenv("LANE_BROWSER") or (
            shutil.which("chromium") if args.engine == "chromium" else None
        )
        browser = engine.launch(headless=True, executable_path=path)
        print("Browser", args.engine, browser.version, flush=True)
        checked = 0
        for width, height in [(390, 844)] if args.quick else [(375, 812), (390, 844), (414, 896)]:
            for zoom in [100] if args.quick else [100, 150]:
                app = Phone(browser, width, height, zoom, folder=folder)
                try:
                    app.flow()
                    checked += len(app.pages)
                finally:
                    app.close()
        if not args.quick:
            for case in ("refusal", "recovery", "minor", "unavailable", "dictation", "lost_ack"):
                app = Phone(
                    browser,
                    voice={"unavailable": "unavailable", "dictation": "fixture"}.get(case, "none"),
                )
                try:
                    getattr(app, case)()
                    checked += len(app.pages)
                finally:
                    app.close()
        browser.close()
        print("Identity & horizontal layout assertions", checked, "passed.")


if __name__ == "__main__":
    main()
