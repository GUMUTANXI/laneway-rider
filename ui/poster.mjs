// Offline QR for a controlled test origin. The default loopback is for emulators.
import qrcode from "qrcode-generator";
import { writeFile } from "node:fs/promises";
const [origin = "http://127.0.0.1:8192", channel = "river-poster", output = "laneway-channel.svg"] =
  process.argv.slice(2);
const link = new URL(origin);
if (
  !(origin === link.origin || origin === link.origin + "/") ||
  !(link.protocol === "https:" || (link.protocol === "http:" && link.hostname === "127.0.0.1")) ||
  link.origin.length > 100 ||
  !/^[a-z0-9:/.-]+$/i.test(link.origin)
) {
  throw new Error(
    "Use a bare HTTPS origin (or HTTP on 127.0.0.1). Do not include any path, credentials or query parameters.",
  );
}
if (!/^[a-zA-Z][a-zA-Z0-9_-]{0,23}$/.test(channel) || /[0-9]{6}/.test(channel))
  throw new Error("Supply a short non-identifying channel such as river-poster.");
if (!output.endsWith(".svg")) throw new Error("Choose a new .svg file.");
link.searchParams.set("source_channel", channel);
const code = qrcode(0, "Q");
code.addData(link.href, "Byte");
code.make();
const size = code.getModuleCount();
const unit = Math.floor(436 / (size + 8));
const edge = (600 - size * unit) / 2;
let modules = "";
for (let y = 0; y < size; y++)
  for (let x = 0; x < size; x++) if (code.isDark(y, x)) modules += "M" + x + " " + y + "h1v1h-1z";
const caption =
  link.hostname === "127.0.0.1" ? "仅限运行演示的设备 · 回环地址" : "仅供测试 · 请勿填写真实信息";
const content = `<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-CN" role="img" aria-labelledby="title desc" width="600" height="840" viewBox="0 0 600 840">
<title id="title">栖行 · 渠道报名演示</title>
<desc id="desc">${caption} · ${link.href}</desc>
<rect width="600" height="840" rx="34" fill="#073e35"/>
<g font-family="system-ui,sans-serif" text-anchor="middle">
<text x="300" y="63" font-size="22" fill="#d1f080" letter-spacing="4">栖行 / 报名演示</text>
<text x="300" y="145" font-size="56" font-weight="700" fill="#fffdf6">扫码，约个面谈。</text>
<text x="300" y="198" font-size="20" fill="#dff2db">本服务由 AI 提供 · 可随时转人工</text>
<rect x="70" y="236" width="460" height="460" rx="26" fill="#fff"/>
<path shape-rendering="crispEdges" fill="#072d28" transform="translate(${Math.floor(edge)} ${Math.floor(edge + 166)}) scale(${unit})" d="${modules}"/>
<text x="300" y="757" font-size="24" font-weight="600" fill="#d1f080">${channel}</text>
<text x="300" y="798" font-size="18" fill="#fffdf6">${caption}</text>
</g>
</svg>\n`;
await writeFile(output, content, { flag: "wx" });
console.log(output, link.href);
