# Acceptance record · 复验记录

Run on 2026-12-26 with Docker Compose 2.40.3, PostgreSQL 16, Valkey 8.1, Python 3.12, Chromium 156.0.8078.79 and Playwright WebKit 26.5. The release image was built from the checked-in assets and hash-pinned wheels. Initial startup used a new database and key volume without source mounts. A private build environment supplied its local CA to pip through the optional BuildKit secret. Standard public PyPI trust needs no extra file.

## One command

```sh
sh verify.sh
```

Default coverage is the API suite, OpenAPI comparison, Chromium matrix, recovery and performance checks. For a two-engine run use `LANE_WEBKIT=1 sh verify.sh`. In an environment with a preinstalled local browser distribution, set `LANE_WEBKIT_BROWSER` to the compatible WebKit executable and `LANE_BROWSER` to the Chromium executable if needed. Test host libraries and fonts are prerequisites. Source changes to the server or prebuilt UI require `docker compose build app` first.

The two-engine run produced these observations. Exact timings, IDs and relative visit dates change.

```text
Ran 14 tests
OK
OpenAPI snapshot matches
Browser chromium 156.0.8078.79
offline 11.92s, 3/7 to 4/7, reloaded 4/7, two tabs erased
Identity & horizontal layout assertions 229 passed.
Browser webkit 26.5
offline 10.79s, 3/7 to 4/7, reloaded 4/7, two tabs erased
Identity & horizontal layout assertions 229 passed.
All requested suites passed.
```

## 0–7 · 输入和预期结果

| 项 | 复测操作 | 可观察结果 |
|---|---|---|
| 0. 启动 | 在工程根目录执行 `docker compose up`，打开 [本地 H5](http://127.0.0.1:8192/?source_channel=river-poster) | 首页显示告知与独立的电话出口。请求 `/api/v1/ready` 返回 postgres、valkey 均为 true |
| 1. 业务流程 | 按顺序选小青桔、1997-10、栖河街道、兼职、不确定、三天内、第一次做。问“没车可以报名吗？”并选第一站的首个时段 | 进度 7/7。引用栖河站服务手册演示版 2.1 第 2 条，附免责声明。三站可选。预约结果为栖河东站，次日 09:30，含到站提示、模拟导航和虚拟号。可改到白塔南站，再取消 |
| 2. 同意 | 保持复选框未选，改走模拟电话后返回。勾选同意并报名 | 拒绝时按钮禁用且无 POST、无会话 Cookie。同意后仅一次建档，渠道为 river-poster，版本为 2026.12-demo.1，时间含时区。服务端拒绝错误版本、时钟偏差过大和非法渠道 |
| 3. 身份 | [浏览器用例](../tests/browser.py) 的 Phone.see 对各阶段运行同一套断言 | “本服务由 AI 提供 · 可随时转人工”完整可见，顶边和底边在视口内。每引擎共 229 次界面检查，含重复的导航和页面转换 |
| 4. 权利 | 在“我的资料”查看信息，更正为云港街道，下载并解析 JSON，联系人工后返回，在两页打开时撤回 | 副本含新区域和渠道。退出后 Cookie、Web Storage、Cache Storage 清空，另一标签页同步清除，GET /me 返回 401。数据库中资料、关联事件和回执均为 0 |
| 5. 适配 | 运行下方 6 组尺寸和字号，每组重复主流程 | 视口与文档宽度一致，主要内容和动作组件无水平越界。下方 24 张 PNG 是 Chromium 模拟视口的实际页面截图 |
| 6. 恢复 | 3/7 后离线，点兼职，等待 10.1 秒后恢复网络，再刷新。另一用例丢弃服务端已接受的消息响应 | 先保持 3/7，自动恢复至 4/7，刷新仍为 4/7，兼职只出现一次。丢包重发沿用同一操作 ID，只有一条已确认的回答 |
| 7. 自动化 | 执行 `sh verify.sh`，查看最终退出状态 | 14 项 HTTP、数据库与契约测试通过，OpenAPI 与存档相同，移动流程、断网与冷启动测试全绿，退出码 0 |

The server tests also check consent enforcement, a stale tab, record isolation, a cancelled appointment, handoff, a minor fixture, expiry, unknown policies, event authentication and deletion. Browser checks cover the no-microphone path and a simulated local transcription that remains a draft. No microphone recording or real phone call was made.

## Screenshots

To reproduce the screenshots, start the stack and run `python3 tests/browser.py --screens test-results` from a host with the test dependencies. The browser root font is set to 16 px or 24 px to model 100% and 150%. These are emulated touch viewports on Linux. Physical phones, OS text scaling, real mobile networks and speech hardware require separate checks.

| Viewport | Font | Consent | Chat | Stations | Ticket |
|---|---|---|---|---|---|
| 375 × 812 | 100% | [告知](screens/consent-375-100.png) | [问答](screens/chat-375-100.png) | [选站](screens/stations-375-100.png) | [凭证](screens/ticket-375-100.png) |
| 375 × 812 | 150% | [告知](screens/consent-375-150.png) | [问答](screens/chat-375-150.png) | [选站](screens/stations-375-150.png) | [凭证](screens/ticket-375-150.png) |
| 390 × 844 | 100% | [告知](screens/consent-390-100.png) | [问答](screens/chat-390-100.png) | [选站](screens/stations-390-100.png) | [凭证](screens/ticket-390-100.png) |
| 390 × 844 | 150% | [告知](screens/consent-390-150.png) | [问答](screens/chat-390-150.png) | [选站](screens/stations-390-150.png) | [凭证](screens/ticket-390-150.png) |
| 414 × 896 | 100% | [告知](screens/consent-414-100.png) | [问答](screens/chat-414-100.png) | [选站](screens/stations-414-100.png) | [凭证](screens/ticket-414-100.png) |
| 414 × 896 | 150% | [告知](screens/consent-414-150.png) | [问答](screens/chat-414-150.png) | [选站](screens/stations-414-150.png) | [凭证](screens/ticket-414-150.png) |

## Throttled cold start

[The loopback bandwidth fixture](../tests/speed.py) serves only the entry document, CSS, script, logo and continuity endpoint. Every request adds 150 ms. All transfers share 200,000 payload bytes/s (1.6 Mbit/s). The client uses a new Chromium context on each run at 390 × 844. The interaction checkpoint waits for the AI banner, hero, continuity response and completed first paint, clicks the consent box, checks the enabled Start button and waits two animation frames. It never submits consent.

| Run | First contentful paint | Checkbox interaction and paint | Response payload |
|---|---:|---:|---:|
| 1 | 616 ms | 1,362 ms | 62,466 B |
| 2 | 508 ms | 1,571 ms | 62,466 B |
| 3 | 928 ms | 1,370 ms | 62,466 B |

Each run must finish the interaction check in at most 2,000 ms. This is a repeatable local approximation of a constrained 4G link. It does not include cellular radio conditions, remote DNS, production TLS, a live service or a low-end device CPU.

## Independent asset checks

A separate clean `npm ci --ignore-scripts` and `npm run build` reproduced all four files in `ui/dist` byte for byte. The default generated SVG matched [the included poster](channel.svg). Rendering the poster and decoding the result with a separate ZXing reader returned `http://127.0.0.1:8192/?source_channel=river-poster`. A second fictitious HTTPS test returned the correct alternate channel. The generator rejected origin paths, queries, non-loopback HTTP and malformed channel labels. These release checks are separate from the default runtime suite.

See [service boundaries](contracts.md) and the [licensing review](dependencies.md) before integration.
