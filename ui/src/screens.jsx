import React, { useState, useRef, useEffect } from "react";
import { Icon, Rider, MapArt } from "./art";
import { FAQ, LABELS, stamp, voice, VERSION } from "./client";

export function Primary({ children, onClick, disabled = false, icon = "arrow", danger = false, id }) {
  return (
    <button
      type="button"
      className={"primary" + (danger ? " danger" : "")}
      onClick={onClick}
      disabled={disabled}
      data-testid={id}
    >
      {children}
      {icon && <Icon name={icon} size={21} />}
    </button>
  );
}
export function Link({ icon, children, onClick, danger = false, sub }) {
  return (
    <button type="button" className={"rowLink" + (danger ? " red" : "")} onClick={onClick}>
      <Icon name={icon} />
      <span>
        {children}
        {sub && <small>{sub}</small>}
      </span>
      <Icon name="next" size={17} />
    </button>
  );
}
export function Consent({ go, run, waiting }) {
  const [agreed, setAgreed] = useState(false);
  const details = [
    ["paper", "只问七项", "称呼、出生年月、意向区域、岗位、车辆、到岗时间和经验。"],
    ["safe", "只用于报名和预约", "不收身份证、银行卡、人脸或精确位置。"],
    ["time", "保存 24 小时", "到期清除。可查看、更正、下载、撤回并删除，或联系人工。"],
  ];
  return (
    <div className="intro">
      <div className="hero">
        <div className="heroText">
          <span>骑手报名</span>
          <h1>
            选个站点，
            <br />
            约个面谈。
          </h1>
        </div>
        <Rider />
      </div>
      <div className="about">
        <h2>开始前，请先了解</h2>
        <p className="mock">全程模拟，请使用虚构信息。</p>
        <ul className="facts">
          {details.map(([name, heading, content]) => (
            <li key={name}>
              <i>
                <Icon name={name} size={18} />
              </i>
              <div>
                <strong>{heading}</strong>
                <p>{content}</p>
              </div>
            </li>
          ))}
        </ul>
      </div>
      <div className="bottom">
        <label className="accept">
          <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
          <span>我已阅读并同意以上说明</span>
        </label>
        <Primary id="start" disabled={waiting || !agreed} onClick={() => agreed && run("start")}>
          开始报名
        </Primary>
        <button className="smallLink decline" onClick={() => go("phone")}>
          <Icon name="call" size={17} />
          不同意，改用电话咨询
        </button>
      </div>
    </div>
  );
}
function Policy({ info }) {
  return (
    <div className="policy">
      <div className="miniHead">
        <Icon name="book" size={16} />
        政策答疑
      </div>
      <p>{info.answer}</p>
      <small className="source">
        {info.title} · {info.version} · {info.article}
      </small>
      <small>{info.disclaimer}</small>
    </div>
  );
}
function Composer({ me, run, busy, go, notify }) {
  const [value, set] = useState("");
  const current = useRef(0),
    stop = useRef(null);
  useEffect(
    () => () => {
      current.current++;
      stop.current?.();
    },
    [],
  );
  useEffect(() => {
    set("");
  }, [me.version]);
  async function listen() {
    current.current++;
    stop.current?.();
    const id = current.current,
      alive = () => id === current.current;
    const abort = await voice(set, notify, alive);
    if (alive()) stop.current = abort;
    else abort?.();
  }
  function send(text) {
    const q = text.trim();
    if (!q || busy) return;
    const k = Object.keys(LABELS).find((k) => !me.progress.fields.includes(k));
    // Fixture-only UI. Free-form input is never forwarded as an open prompt.
    if (
      !me.quick_replies.includes(q) &&
      !FAQ.includes(q) &&
      q !== "转人工" &&
      !(k === "birth_ym" && /^\d{4}[-年./]\d{1,2}月?$/.test(q))
    ) {
      if (q.includes("？") || q.includes("?")) {
        const fixed = q.match(/钱|薪|工资|收入|报酬/)
          ? FAQ[1]
          : q.match(/车|租/)
            ? FAQ[0]
            : q.match(/带|准备|材料/)
              ? FAQ[2]
              : q.match(/时间|改约/)
                ? FAQ[3]
                : "其他咨询？";
        run("say", fixed);
        return;
      }
      notify(k === "birth_ym" ? "请填示例年月，如 1998-02。" : "请用演示选项，或输入带问号的政策问题。");
      return;
    }
    run("say", q);
  }
  return (
    <div className="composer">
      {me.mode === "ready" && (
        <Primary onClick={() => go("stations")} disabled={busy} id="find">
          选站点和时段
        </Primary>
      )}
      {me.mode === "booked" && (
        <Primary onClick={() => go("result")} disabled={busy}>
          查看预约凭证
        </Primary>
      )}
      <div className="picks">
        {me.quick_replies.map((q) => (
          <button className="chip" disabled={busy} key={q} onClick={() => send(q)}>
            {q}
          </button>
        ))}
      </div>
      <form
        className="entry"
        onSubmit={(e) => {
          e.preventDefault();
          send(value);
        }}
      >
        <button type="button" aria-label="本机语音输入" className="square" onClick={listen} disabled={busy}>
          <Icon name="mic" size={22} />
        </button>
        <input
          type="text"
          aria-label="输入回复"
          autoComplete="off"
          maxLength="88"
          value={value}
          onChange={(e) => set(e.target.value)}
          placeholder={me.progress.done === 1 ? "示例 1998-05" : "输入回复或政策问题"}
        />
        <button className="send" type="submit" disabled={!value.trim() || busy} aria-label="发送">
          <Icon name="send" size={21} />
        </button>
      </form>
    </div>
  );
}
export function Chat({ me, run, go, busy, notify }) {
  const feed = useRef(null);
  useEffect(() => {
    const r = feed.current;
    function down() {
      r.scrollTop = r.scrollHeight;
    }
    down();
    const ob = new ResizeObserver(down);
    ob.observe(r);
    return () => ob.disconnect();
  }, [me.version]);
  const { done, fields } = me.progress;
  const last = me.history.at(-1);
  const show = !last || (last.text !== me.question && (!last.policy || done < 7));
  return (
    <div className="chat">
      <div className="progress">
        <div className="between">
          <strong>
            报名进度 <b>{done}/7</b>
          </strong>
          <button className="miniAction" onClick={() => go("faq")}>
            <Icon name="book" size={16} />
            问政策
          </button>
        </div>
        <div className="rail" aria-hidden="true">
          {Object.keys(LABELS).map((k, i) => (
            <i key={k} className={i < done ? "full" : ""} />
          ))}
        </div>
        <button className="doneList" onClick={() => go("profile")}>
          {done ? "已填 · " + fields.map((k) => LABELS[k]).join("、") : "尚未填写 · 仅使用演示信息"}
          <Icon name="next" size={14} />
        </button>
      </div>
      <div className="feed" ref={feed} role="log" aria-label="报名对话" aria-live="polite">
        <div className="chatHeading">栖行助手 · 模拟对话</div>
        {me.history.map((it, i) => (
          <div key={i} className={"line " + it.side}>
            {it.side === "agent" && <img src="/mark.svg" alt="" width="32" height="32" />}
            {it.policy ? <Policy info={it.policy} /> : <p className="bubble">{it.text}</p>}
          </div>
        ))}
        {show && (
          <div className="line agent">
            <img src="/mark.svg" alt="" width="32" height="32" />
            <p className="bubble">{me.question}</p>
          </div>
        )}
      </div>
      <Composer {...{ me, run, busy, go, notify }} />
    </div>
  );
}
export function Faq({ run }) {
  return (
    <section className="padded">
      <h1>你想了解什么？</h1>
      <p className="lede">回答附模拟手册版本与条款。未收录的问题请找人工确认。</p>
      <div className="sheet">
        {FAQ.map((q) => (
          <Link key={q} icon="message" onClick={() => run("say", q)}>
            {q}
          </Link>
        ))}
      </div>
    </section>
  );
}
export function Profile({ me, go, run, select, busy }) {
  const paused = me.mode === "handoff";
  return (
    <section className="padded">
      <h1>我的报名信息</h1>
      <p className="lede">
        演示数据将于 {stamp(me.candidate.retention_until, true)} 自动删除。以下时间均为北京时间。
      </p>
      {paused && (
        <button className="miniAction" onClick={() => run("resume")}>
          返回助手后可更正
        </button>
      )}
      <div className="sheet details">
        {Object.entries(LABELS).map(([key, label]) => (
          <button
            className="editable"
            key={key}
            onClick={() => select(key)}
            disabled={busy || paused || !me.display[key]}
          >
            <span>{label}</span>
            <strong>{me.display[key] || "待填写"}</strong>
            {me.display[key] && !paused && <Icon name="edit" size={17} />}
          </button>
        ))}
      </div>
      <p className="metadata">
        入口渠道 {me.candidate.source_channel}
        <br />
        同意于 {stamp(me.candidate.consent_at, true)}
        <br />
        告知版本 {VERSION}
      </p>
      <div className="sheet">
        <Link icon="copy" onClick={() => run("download")}>
          下载信息副本
        </Link>
        <Link icon="human" onClick={() => go("help")}>
          联系人工
        </Link>
        <Link icon="lock" danger onClick={() => go("erase")}>
          撤回授权并删除
        </Link>
      </div>
    </section>
  );
}
export function Edit({ me, field, run, busy }) {
  const [value, set] = useState(me.display[field]);
  return (
    <section className="padded">
      <span className="eyebrow">更正资料</span>
      <h1>更正{LABELS[field]}</h1>
      <p className="lede">原值为「{me.display[field]}」。更正后将清空旧对话，其他已填内容保留。</p>
      <div className="stack">
        {me.choices[field].map((q) => (
          <button className="option" aria-pressed={value === q} onClick={() => set(q)} key={q}>
            {q}
            {value === q && <Icon name="check" />}
          </button>
        ))}
        {field === "birth_ym" && (
          <input
            autoComplete="off"
            aria-label="输入示例出生年月"
            value={value}
            onChange={(e) => set(e.target.value)}
            maxLength="7"
          />
        )}
      </div>
      <Primary
        disabled={busy || !value || value === me.display[field]}
        onClick={() => run("correct", { field, value })}
        icon="check"
      >
        保存更正
      </Primary>
    </section>
  );
}
export function Confirm({ icon, title, body, yes, no, onYes, onNo, busy, danger }) {
  return (
    <section className="padded">
      <div className="disc">
        <Icon name={icon} size={32} />
      </div>
      <h1>{title}</h1>
      <p className="lede">{body}</p>
      <Primary disabled={busy} onClick={onYes} danger={danger} icon={danger ? null : "arrow"}>
        {yes}
      </Primary>
      {no && (
        <button className="smallLink" onClick={onNo}>
          {no}
        </button>
      )}
    </section>
  );
}
