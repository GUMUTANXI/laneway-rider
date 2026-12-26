import React from "react";
import { MapArt, Icon } from "./art";
import { Primary, Link, Confirm } from "./screens";
import { stamp } from "./client";
const equal = (a, b) => Date.parse(a) === Date.parse(b);
export function Stations({ me, stations, pick, choose, go, back, busy }) {
  const current = me.booking;
  return (
    <section className="padded place">
      <h1>{current ? "重新选择面谈时间" : "选一个方便的站点"}</h1>
      <p className="lede">距离从模拟起点算起，时间为北京时间。点击时段后再确认。</p>
      {stations.map((s, i) => (
        <article key={s.id} className="station">
          <div className="between">
            <h2>
              <i>0{i + 1}</i>
              {s.name}
            </h2>
            <span className="green">{s.distance_km} km</span>
          </div>
          <p>{s.address}</p>
          <b className="quota">在招 {s.open_quota} 人</b>
          <div className="times">
            {s.slots.map((t) => {
              const here = current?.station_id === s.id && equal(current.slot_start, t);
              const chosen = pick?.station_id === s.id && equal(pick.slot_start, t);
              return (
                <button
                  key={t}
                  className="slot"
                  data-slot={s.id.slice(-1) + "-" + s.slots.indexOf(t)}
                  disabled={here || busy}
                  aria-pressed={!!chosen}
                  onClick={() => choose({ station_id: s.id, slot_start: t })}
                >
                  {stamp(t)}
                  {here ? " · 已约" : ""}
                </button>
              );
            })}
          </div>
        </article>
      ))}
      {!stations.length && <p role="status">正在读取演示站点…</p>}
      <div className="confirmSite">
        <Primary id="confirm-site" disabled={!pick || busy} onClick={() => go("review")}>
          {pick
            ? stations.find((x) => x.id === pick.station_id)?.name + " · " + stamp(pick.slot_start)
            : "请选择时段"}
        </Primary>
      </div>
    </section>
  );
}
export function Review({ pick, stations, me, go, run, busy }) {
  const s = stations.find((x) => x.id === pick?.station_id);
  if (!s) return null;
  return (
    <section className="padded">
      <span className="eyebrow">预约前核对</span>
      <h1>确认面谈信息</h1>
      <div className="sheet review">
        <h2>{s.name}</h2>
        <p>
          <Icon name="time" />
          {stamp(pick.slot_start, true)}
        </p>
        <p>
          <Icon name="location" />
          {s.address}
        </p>
      </div>
      <p className="lede">
        {me.booking ? "新时段确认成功后，原预约才会取消。" : "提交后可以改约或取消。"}
        本次仅作模拟，不会发出真实邀请。
      </p>
      <Primary onClick={() => run("book", pick)} disabled={busy} icon="check" id="book">
        {me.booking ? "确认改约" : "确认预约"}
      </Primary>
      <button className="smallLink" onClick={() => go("stations")}>
        返回选择
      </button>
    </section>
  );
}
export function Ticket({ me, stations, go }) {
  const b = me.booking,
    s = stations.find((x) => x.id === b?.station_id);
  if (!b) return null;
  return (
    <section className="padded ticketPage">
      <div className="ticket">
        <div className="ticketHead">
          <div className="readyStamp">
            <Icon name="check" size={18} />
            已预约
          </div>
          <b>演示凭证</b>
        </div>
        <h1>{s?.name || "面谈预约"}</h1>
        <p>{stamp(b.slot_start, true)} · 北京时间</p>
        <div className="perforation" />
        <div className="insideTicket">
          <Icon name="location" size={20} />
          <span>{s?.address || "站点详情加载中"}</span>
        </div>
        <div className="ticketGroup">
          <button onClick={() => go("directions")} disabled={!s}>
            <Icon name="map" size={18} />
            导航
          </button>
          <button onClick={() => go("stationPhone")} disabled={!s}>
            <Icon name="call" size={18} />
            拨站长虚拟号
          </button>
        </div>
      </div>
      <div className="arrival">
        <h2>到站须知</h2>
        <p>提前 10 分钟到白色服务台，出示此页。请勿转账，勿在对话里上传证件。</p>
        <small>模拟站点与演示时段，请勿实际前往。</small>
      </div>
      <div className="sheet">
        <Link icon="calendar" onClick={() => go("stations")}>
          改约
        </Link>
        <Link icon="message" onClick={() => go("chat")}>
          继续问政策
        </Link>
        <Link icon="close" danger onClick={() => go("cancel")}>
          取消预约
        </Link>
      </div>
    </section>
  );
}
export function Route({ s, back }) {
  return (
    <section className="padded">
      <span className="eyebrow">演示导航 · 不获取定位</span>
      <h1>{s.name}</h1>
      <p className="lede">{s.address}</p>
      <div className="sheet">
        <MapArt index={Number(s.id.slice(-1))} />
        <div className="route">
          <b>模拟起点 · {s.distance_km} km</b>
          {s.directions.map((d, i) => (
            <p key={i}>
              <i>{i + 1}</i>
              {d}
            </p>
          ))}
        </div>
      </div>
      <p className="lede">这是虚构路线，仅用于验证导航入口。</p>
      <Primary onClick={back} icon="back">
        返回凭证
      </Primary>
    </section>
  );
}
export function Phone({ s, back }) {
  const [on, setOn] = React.useState(false);
  return (
    <Confirm
      icon="call"
      title={on ? "已接通模拟专线" : s ? "联系" + s.name + "站长" : "电话咨询"}
      body={
        on
          ? s
            ? "模拟语音提示：面谈请提前十分钟到达。"
            : "模拟语音提示：可以先咨询岗位和车辆要求，无须填写资料。"
          : "演示虚拟号 " +
            (s?.virtual_line || "DEMO-00") +
            "。仅在本页面模拟，不拨真实号码，也不会产生费用。"
      }
      yes={on ? "挂断" : "拨打虚拟号（模拟）"}
      no="返回"
      onYes={() => setOn(!on)}
      onNo={back}
    />
  );
}
