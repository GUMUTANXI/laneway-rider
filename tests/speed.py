"""Throttled cold navigation check. A local HTTP fixture, no radio or device lab."""

import http.client
import os
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

UPSTREAM = int(os.getenv("LANE_PORT", "8192"))
START = "/?source_channel=river-poster"
ALLOWED = {START, "/laneway.js", "/laneway.css", "/mark.svg", "/api/v1/continuity"}
RTT = 0.150
BYTES_PER_SEC = 200_000
PAYLOAD = threading.Lock()


class Traffic(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path not in ALLOWED:
            self.send_error(404)
            return
        time.sleep(RTT)
        with_http = http.client.HTTPConnection("127.0.0.1", UPSTREAM, timeout=5)
        try:
            with_http.request("GET", self.path, headers={"Accept-Encoding": "gzip"})
            upstream = with_http.getresponse()
            body = upstream.read()
            self.send_response(upstream.status)
            for header in (
                "Content-Type",
                "Content-Encoding",
                "Content-Security-Policy",
                "Permissions-Policy",
                "Referrer-Policy",
            ):
                value = upstream.getheader(header)
                if value:
                    self.send_header(header, value)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            for index in range(0, len(body), 4096):
                chunk = body[index : index + 4096]
                with PAYLOAD:
                    time.sleep(len(chunk) / BYTES_PER_SEC)
                    self.wfile.write(chunk)
                    self.server.count += len(chunk)
                    self.server.fetched.add(self.path)
        finally:
            with_http.close()


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Traffic) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        engine = pw.chromium.launch(
            headless=True, executable_path=os.getenv("LANE_BROWSER") or shutil.which("chromium")
        )
        try:
            print("Chromium", engine.version, "· 1.6 Mbit/s shared payload · 150 ms/request added")
            for n in range(1, 4):
                server.count = 0
                server.fetched = set()
                ctx = engine.new_context(
                    viewport=dict(width=390, height=844),
                    device_scale_factor=1,
                    is_mobile=True,
                    has_touch=True,
                    locale="zh-CN",
                )
                try:
                    t = ctx.new_page()
                    t.set_default_timeout(7000)
                    t.goto("http://127.0.0.1:" + str(server.server_port) + START)
                    t.wait_for_function("""()=> {
                       const h=document.querySelector('#identity')
                       return h && h.innerText.includes('本服务由 AI 提供')
                        && document.querySelector('.hero') && document.querySelector('main[aria-busy=false]')
                        && performance.getEntriesByName("first-contentful-paint").length
                        && performance.getEntriesByType("resource").some(r=>r.name.endsWith('/api/v1/continuity')&&r.responseEnd>0)
                    }""")
                    t.get_by_role("checkbox").check()
                    t.get_by_test_id("start").wait_for()
                    t.wait_for_function(
                        "()=>!document.querySelector('[data-testid=start]').disabled"
                    )
                    fcp, usable = (
                        t.evaluate("""()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>
                       done([performance.getEntriesByName("first-contentful-paint")[0].startTime,performance.now()]))))""")
                    )
                    print(
                        f"Cold {n}: FCP {fcp:.0f} ms · checkbox enabled Start + paint {usable:.0f} ms · {server.count} bytes"
                    )
                    assert server.fetched >= ALLOWED - {"/mark.svg"}, server.fetched
                    assert 0 < fcp <= usable <= 2000, (fcp, usable)
                finally:
                    ctx.close()
        finally:
            engine.close()
            server.shutdown()


if __name__ == "__main__":
    main()
