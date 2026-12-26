export const VERSION = "2026.12-demo.1";
export const IDENTITY = "本服务由 AI 提供 · 可随时转人工";
export const LABELS = {
  name_token: "称呼",
  birth_ym: "出生年月",
  area_text: "意向区域",
  job_type: "岗位意向",
  has_ebike: "电动车",
  start_text: "到岗时间",
  experience_text: "配送经验",
};
export const FAQ = ["没车可以报名吗？", "收入怎么算？", "到站带什么？", "面谈时间能改吗？"];
export function entry() {
  const raw = new URL(location.href).searchParams.get("source_channel") || "direct";
  return /^[a-zA-Z][a-zA-Z0-9_-]{0,23}$/.test(raw) && !/[0-9]{6}/.test(raw) ? raw : "direct";
}
export function stamp(date, full = false) {
  const t = new Date(Date.parse(date) + 8 * 3600000).toISOString();
  const day = Number(t.slice(5, 7)) + "月" + Number(t.slice(8, 10)) + "日";
  return (full ? t.slice(0, 4) + "年" : "") + day + " " + t.slice(11, 16);
}
export const source = entry();
export async function fetchAPI(path, spec = {}) {
  const { method = "GET", data, version, id, signal } = spec;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  const stop = () => controller.abort();
  signal?.addEventListener("abort", stop);
  try {
    const headers = { Accept: "application/json" };
    if (data !== undefined) headers["Content-Type"] = "application/json";
    if (version) {
      headers["X-Revision"] = String(version);
      headers["Idempotency-Key"] = id;
    }
    const res = await fetch("/api/v1" + path, {
      method,
      headers,
      credentials: "same-origin",
      redirect: "error",
      cache: "no-store",
      referrerPolicy: "no-referrer",
      signal: controller.signal,
      body: data === undefined ? undefined : JSON.stringify(data),
    });
    const dto = await res.json();
    if (!res.ok)
      throw Object.assign(new Error(dto.message || "稍后再试"), { status: res.status, code: dto.code });
    return dto;
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", stop);
  }
}
function mutation(state, method, data) {
  return { method, data, version: state?.version, id: crypto.randomUUID() };
}
// Keep the same operation ID after a dropped acknowledgement. Only one queue entry,
// held in memory. No applicant data, pending answers or identifiers in Web Storage.
export function operation(state, action, data) {
  switch (action) {
    case "start":
      return [
        "/agent/sessions",
        {
          method: "POST",
          data: {
            accepted: true,
            source_channel: source,
            consent_at: new Date().toISOString(),
            consent_version: VERSION,
          },
        },
      ];
    case "restore":
      return ["/continuity", {}];
    case "say":
      return ["/agent/sessions/" + state.session_id + "/messages", mutation(state, "POST", { text: data })];
    case "handoff":
    case "resume":
      return ["/me/" + action, mutation(state, "POST", {})];
    case "correct":
      return ["/me", mutation(state, "PATCH", data)];
    case "delete":
      return ["/me", { method: "DELETE" }];
    case "book":
      return [
        state.booking ? "/bookings/" + state.booking.id : "/bookings",
        mutation(state, state.booking ? "PUT" : "POST", data),
      ];
    case "cancel":
      return ["/bookings/" + state.booking.id, mutation(state, "DELETE")];
    case "load":
      return ["/stations", {}];
    case "download":
      return ["/me/export", {}];
    default:
      throw new Error("Unknown action");
  }
}
export function saveJSON(data) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "laneway-sample.json";
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1200);
}
export async function voice(onText, notice, alive) {
  const R = window.SpeechRecognition || window.webkitSpeechRecognition;
  const fallback = "本机语音暂不可用。请打字，或使用上方的快捷选项。";
  if (!R || typeof R.available !== "function" || !("processLocally" in R.prototype)) {
    notice(fallback);
    return;
  }
  try {
    const status = await R.available({ langs: ["zh-CN"], processLocally: true });
    if (!alive()) return;
    if (status !== "available") {
      notice(fallback);
      return;
    }
    const r = new R();
    r.lang = "zh-CN";
    r.continuous = false;
    r.interimResults = false;
    r.processLocally = true;
    if (r.processLocally !== true) {
      notice(fallback);
      return;
    }
    let finished = false;
    r.onresult = (e) => {
      if (!alive()) return;
      const text = e.results?.[0]?.[0]?.transcript?.trim();
      if (!text) {
        notice(fallback);
        return;
      }
      finished = true;
      onText(text.replace(/[。，！]$/u, "").slice(0, 88));
      notice("本机转写完成。请核对内容再发送。");
    };
    r.onerror = () => {
      if (alive()) notice(fallback);
    };
    r.onend = () => {
      if (!finished && alive()) notice(fallback);
    };
    notice("正在本机听写，请说一个演示选项。");
    r.start();
    return () => {
      finished = true;
      r.abort();
    };
  } catch {
    if (alive()) notice(fallback);
  }
}
