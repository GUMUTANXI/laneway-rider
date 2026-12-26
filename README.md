# Laneway · 栖行

A mobile-first React demo for a courier applicant. Start from a campaign link, give consent, complete a seven-item conversation, ask a sourced policy question and book a visit. The Chinese H5 ships with compiled assets and local FastAPI test doubles. All places, policies, people, routes and calls are fictional.

<p>
<img alt="Consent and privacy choices" src="docs/screens/consent-390-100.png" width="23%">
<img alt="Conversation at four of seven" src="docs/screens/chat-390-100.png" width="23%">
<img alt="Station times" src="docs/screens/stations-390-100.png" width="23%">
<img alt="Appointment and directions" src="docs/screens/ticket-390-100.png" width="23%">
</p>

## Run locally · 本地体验

Use Docker with Compose v2 and BuildKit. Allow image and wheel downloads on the first build. Run in the project root.

```sh
docker compose up
```

打开 [带渠道标记的报名页](http://127.0.0.1:8192/?source_channel=river-poster)。启动时会生成本机演示密钥和数据库卷，不需要云服务账户、模型密钥、前端编译或手工建表。只绑定回环地址。端口被占用时可先执行 `export LANE_PORT=8193`，随后将链接中的端口改成 8193，测试会读取相同的环境变量。

1. **先看告知。** 保持未勾选，验证“开始报名”不可用。“不同意，改用电话咨询”可在不建档的情况下体验本地模拟电话。
2. **填写演示选项。** 勾选同意，依次点选“小青桔、1997-10、栖河街道、兼职、不确定、三天内、第一次做”。随时可点顶部 AI 标识联系人工。请勿填写真实资料。
3. **核对出处。** 点“问政策”，选择“没车可以报名吗？”。检查回答、演示手册版本、第 2 条和免责声明。进度仍为 7/7。
4. **预约面谈。** 选栖河东站第一场，复核时段并确认。查看路线与到站提示，试拨站长模拟虚拟号，再改约到白塔南站或取消预约。日期相对于运行当天，北京时间显示。
5. **检查个人权利。** 在“我的资料”更正意向区域，下载 JSON 副本。撤回并删除后刷新，页面回到未勾选状态。已下载文件由操作者保管。
6. **模拟断网。** 再开一轮，在 3/7 时离线，点“兼职”。恢复网络后进度变成 4/7，刷新仍保持。已确认进度保存到服务端，未确认操作只在当前标签页内存中等待。离线时关闭标签页会丢失未提交的输入。

## Verify · 一条命令复验

```sh
sh verify.sh
```

This starts the stack, runs live API and database checks, compares the served OpenAPI document to the snapshot, runs the full Chromium mobile suite and measures three throttled cold loads. The last line should be `All requested suites passed.`

Host prerequisites for verification are POSIX sh, Python 3.10+ with venv, and standard Playwright browser libraries with CJK fonts. The script reuses Playwright 1.62.0 if present or installs it in a project-local virtual environment. It uses system Chromium if available and downloads Playwright Chromium otherwise. A browser install may require host packages. To include the second engine, run `LANE_WEBKIT=1 sh verify.sh` on a host that supports Playwright WebKit. Install test browsers and OS dependencies using your normal approved method. The app itself needs only Docker.

- [Verification log, screenshots and test inputs](docs/verification.md)
- [Service boundaries, consent, recovery and events](docs/contracts.md)
- [OpenAPI snapshot](docs/openapi.json) · [local OpenAPI](http://127.0.0.1:8192/api/v1/openapi.json)
- [Package inventory and licensing exception](docs/dependencies.md) · [Third-party notices](docs/NOTICE.txt)
- [Loopback channel poster](docs/channel.svg) · [Offline QR generator](ui/poster.mjs)

## What is real here

The H5, same-origin requests, session recovery, file download, PostgreSQL transactions, Valkey station cache and signed local delivery are exercised end to end. The dialogue, policy references, scheduling inventory, handoff queue, virtual number and directions are test doubles. There are no calls to employers, model providers, map services or phone networks. Only on-device speech recognition with a preinstalled language pack is permitted. On unsupported browsers, type or use the quick replies.

这是供验收的独立 H5。未包含微信小程序、账号认证、真实站点容量管理、保险箱解密、模型服务或生产部署。示例不判断录用或淘汰。上线前需对接真实授权服务、核对政策与隐私文本，并在目标手机和网络上实测。Python 3.12 所用的 `typing-extensions` 采用 PSF-2.0 许可，若项目只准入 MIT、Apache-2.0、BSD 与 PostgreSQL 许可，须先确认例外。

## Rebuild or generate a poster

Node 22 and npm are only needed to change the prebuilt client or generate another poster.

```sh
cd ui
npm ci --ignore-scripts
npm run build
node poster.mjs http://127.0.0.1:8192 river-poster ../local-poster.svg
cd ..
docker compose up --build
```

The generator writes a **new** SVG and refuses to overwrite an existing file. Use a short channel without identifiers. A loopback QR opens on the device scanning it. To test across devices, replace the origin with an approved HTTPS test host that already serves this app. The generator only writes a file. It never publishes the app or sends a request.

Use `docker compose down` to stop local services while retaining their volumes. Use a fresh Compose project name and a free port to isolate independent reviews.
