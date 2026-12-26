import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { fetchAPI, operation, saveJSON, IDENTITY } from "./client";
import { Icon } from "./art";
import { Consent, Chat, Profile, Faq, Edit, Confirm } from "./screens";
import { Stations, Ticket, Review, Route, Phone } from "./booking";
import "./style.css";
const labels = {
  chat: "报名助手",
  profile: "我的资料",
  intro: "骑手报名",
  faq: "政策答疑",
  edit: "更正资料",
  stations: "选择站点",
  review: "预约确认",
  result: "面谈凭证",
  phone: "电话咨询",
  stationPhone: "站长专线",
  directions: "站点路线",
  cancel: "取消预约",
  erase: "撤回授权",
  help: "人工咨询",
  handoff: "转人工",
  minor: "提示",
  cleared: "已清除",
};
const home = (s) =>
  !s ? "intro" : { handoff: "handoff", booked: "result", minor: "minor" }[s.mode] || "chat";
function App() {
  const [me, setMe] = useState(null),
    [screen, page] = useState("intro"),
    [stack, trail] = useState([]);
  const [feedback, notify] = useState(""),
    [ready, setReady] = useState(false);
  const [stations, setStations] = useState([]),
    [pick, choose] = useState(null),
    [field, setField] = useState("");
  const [busy, setBusy] = useState(false),
    [delayed, setDelayed] = useState(false),
    [offline, setOffline] = useState(!navigator.onLine);
  const current = useRef(null),
    chan = useRef(null),
    sequence = useRef(0),
    main = useRef(null);
  const go = (v) => {
    if (v !== screen) {
      trail((p) => [...p, screen]);
      page(v);
      notify("");
    }
  };
  const back = () => {
    page(stack.at(-1) || home(me));
    trail((s) => s.slice(0, -1));
    notify("");
  };
  function reset(name) {
    trail([]);
    page(name);
    notify("");
    choose(null);
    setField("");
  }
  function wipe(name, announce = true) {
    sequence.current++;
    current.current?.controller?.abort();
    current.current = null;
    setBusy(false);
    setDelayed(false);
    setMe(null);
    setStations([]);
    reset(name);
    setReady(true);
    if (announce) chan.current?.postMessage("forgotten");
  }
  function run(action, data) {
    if (current.current) return;
    let spec = operation(me, action, data);
    if (action === "start" && !ready) return;
    const job = { action, spec, serial: ++sequence.current, running: false };
    current.current = job;
    execute(job);
  }
  async function execute(job) {
    if (!job || current.current !== job || job.running) return;
    const active = () => job.serial === sequence.current;
    const { action, spec } = job;
    const controller = new AbortController();
    job.controller = controller;
    job.running = true;
    setBusy(true);
    notify("");
    setDelayed(false);
    try {
      if (!navigator.onLine) throw new TypeError();
      const [path, options] = spec;
      let dto = await fetchAPI(path, { ...options, signal: controller.signal });
      if (!active()) return;
      if (action === "delete") {
        wipe("cleared");
        return;
      }
      if (action === "download") {
        saveJSON(dto);
        notify("已生成 JSON 副本，请在下载列表中查看。");
        return;
      }
      if (action === "load") {
        setStations(dto);
        return;
      }
      if (["say", "start"].includes(action)) dto = await fetchAPI("/me", { signal: controller.signal });
      if (!active()) return;
      setMe(dto);
      setReady(true);
      if (action === "correct" && dto.mode !== "minor") {
        reset("profile");
        notify("更正已保存");
        return;
      }
      if (action === "say" && !["minor", "handoff"].includes(dto.mode)) {
        reset("chat");
        return;
      }
      reset(home(dto));
      if (action === "cancel") notify("预约已取消，报名资料仍保留。");
    } catch (e) {
      if (!active()) return;
      if (e.status === 401) {
        wipe("intro", false);
        notify("会话已结束，请重新开始。");
        return;
      }
      if (!e.status || e.status >= 500) {
        job.waiting = true;
        setDelayed(true);
        return;
      }
      if (e.status === 409) {
        try {
          const fresh = await fetchAPI("/continuity", { signal: controller.signal });
          if (!active()) return;
          setMe(fresh);
          setStations([]);
          reset(home(fresh));
        } catch {
          job.waiting = true;
          setDelayed(true);
          return;
        }
      }
      notify(e.message);
    } finally {
      job.running = false;
      if (active()) {
        setBusy(false);
        if (!job.waiting) current.current = null;
      }
    }
  }
  function retry() {
    const job = current.current;
    if (!job || job.running) return;
    job.waiting = false;
    execute(job);
  }
  useEffect(() => {
    const online = () => {
      setOffline(false);
      if (current.current?.waiting) retry();
    };
    const down = () => setOffline(true);
    const show = (e) => {
      if (e.persisted) location.reload();
    };
    window.addEventListener("online", online);
    window.addEventListener("offline", down);
    window.addEventListener("pageshow", show);
    if (typeof BroadcastChannel !== "undefined") {
      const bc = new BroadcastChannel("laneway-privacy-v1");
      bc.onmessage = (e) => {
        if (e.data === "forgotten") wipe("cleared", false);
      };
      chan.current = bc;
    }
    run("restore");
    return () => {
      window.removeEventListener("online", online);
      window.removeEventListener("offline", down);
      window.removeEventListener("pageshow", show);
      chan.current?.close();
    };
  }, []);
  useEffect(() => {
    if (!delayed || offline) return;
    const timer = setTimeout(retry, 2400);
    return () => clearTimeout(timer);
  }, [delayed, offline]);
  useEffect(() => {
    main.current?.scrollTo(0, 0);
    document.title = labels[screen] + " · 栖行演示";
    if (me && ["result", "stations"].includes(screen) && !stations.length && !current.current) run("load");
  }, [screen, stations.length, me?.session_id]);
  const held = busy || delayed;
  const selected = stations.find((s) => s.id === me?.booking?.station_id);
  const canBack = stack.length > 0 || screen === "profile" || screen === "edit";
  const human = () => {
    if (!me || ["minor", "handoff"].includes(me.mode)) go("phone");
    else go("help");
  };
  const props = { go, back, me, stations, pick, choose, run, notify, busy: held };
  function body() {
    if (screen === "cleared")
      return (
        <Confirm
          icon="safe"
          title="资料和会话已删除"
          body="授权已撤回，本端状态和服务端记录均已清除。已下载的副本由你自行保管。"
          yes="回到首页"
          onYes={() => reset("intro")}
        />
      );
    if (screen === "phone") return <Phone back={back} />;
    if (!me) return <Consent go={go} run={run} waiting={!ready || held} />;
    switch (screen) {
      case "chat":
        return <Chat {...props} />;
      case "profile":
        return (
          <Profile
            {...props}
            select={(k) => {
              setField(k);
              go("edit");
            }}
          />
        );
      case "edit":
        return <Edit {...props} field={field} />;
      case "faq":
        return <Faq run={run} />;
      case "stations":
        return <Stations {...props} />;
      case "review":
        return <Review {...props} />;
      case "result":
        return <Ticket {...props} />;
      case "directions":
        return <Route s={selected} back={back} />;
      case "stationPhone":
        return <Phone s={selected} back={back} />;
      case "cancel":
        return (
          <Confirm
            icon="calendar"
            title="要取消这次面谈吗？"
            body="取消后原时段将释放，已填的七项资料仍保留，可以重新预约。"
            yes="确认取消预约"
            no="保留预约"
            busy={held}
            danger
            onYes={() => run("cancel")}
            onNo={back}
          />
        );
      case "erase":
        return (
          <Confirm
            icon="lock"
            title="撤回授权并删除？"
            body="所有报名资料、对话和预约都会立即删除，不能恢复。本次操作不会删除已下载到设备的副本。"
            yes="确认撤回并删除"
            no="暂不删除"
            danger
            busy={held}
            onYes={() => run("delete")}
            onNo={back}
          />
        );
      case "help":
        return (
          <Confirm
            icon="human"
            title="需要人工协助？"
            body="可以暂停助手，登记转人工请求。演示只记录在本地，不会把资料发给外部人员。"
            yes="确认转人工"
            no="使用模拟电话"
            busy={held}
            onYes={() => run("handoff")}
            onNo={() => go("phone")}
          />
        );
      case "handoff":
        return (
          <Confirm
            icon="human"
            title="已转入模拟人工队列"
            body={me.question}
            yes="查看模拟专线"
            no="回到报名助手"
            busy={held}
            onYes={() => go("phone")}
            onNo={() => run("resume")}
          />
        );
      case "minor":
        return (
          <Confirm
            icon="flag"
            title="感谢你的关注"
            body={me.question + " 仍可通过模拟专线咨询。"}
            yes="清除会话并退出"
            no="电话咨询"
            busy={held}
            onYes={() => run("delete")}
            onNo={() => go("phone")}
          />
        );
      default:
        return null;
    }
  }
  return (
    <div className="app" data-screen={screen}>
      <header>
        <div className="top">
          {canBack ? (
            <button className="brand" onClick={back} aria-label="返回上一步">
              <Icon name="back" size={21} />
              {labels[screen]}
            </button>
          ) : (
            <div className="brand">
              <img alt="" width="29" height="29" src="/mark.svg" />
              栖行<span>报名演示</span>
            </div>
          )}
          {me && screen !== "profile" && screen !== "edit" && screen !== "erase" && me.mode !== "minor" ? (
            <button className="profileBtn" onClick={() => go("profile")}>
              <Icon name="person" size={16} />
              我的资料
            </button>
          ) : (
            <button className="profileBtn" onClick={human}>
              <Icon name="human" size={17} />
              人工咨询
            </button>
          )}
        </div>
        <button id="identity" onClick={human}>
          <Icon name="spark" size={16} />
          <span>{IDENTITY}</span>
          <Icon name="next" size={14} />
        </button>
      </header>
      {(offline || delayed) && (
        <div role="status" className="banner">
          <span>
            {offline
              ? delayed
                ? "已离线，联网后重试本次操作。"
                : "已离线，已保存的进度不丢失。"
              : "连接中断，正在尝试恢复…"}
          </span>
          {delayed && !offline && <button onClick={retry}>重试</button>}
        </div>
      )}
      {feedback && (
        <div className="banner note" role="status">
          <span>{feedback}</span>
          <button aria-label="关闭提示" onClick={() => notify("")}>
            <Icon name="close" size={15} />
          </button>
        </div>
      )}
      <main aria-busy={busy} ref={main} className={screen === "chat" ? "fixed" : ""}>
        {body()}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
