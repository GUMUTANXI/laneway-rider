"""Deterministic task-1 double. Only fixture values and fixed prompts are retained."""

import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from .models import VERSION, Candidate, Fault

CST = timezone(timedelta(hours=8))
FIELDS = {
    "name_token": ("怎么称呼你？请选择一个演示代号。", ("小风筝", "小青桔", "小浪花")),
    "birth_ym": ("出生年月是哪年哪月？示例只填到月。", ("2000-03", "1997-10", "2003-06")),
    "area_text": ("更想在哪个片区跑单？", ("栖河街道", "白塔街道", "云港街道")),
    "job_type": ("想找哪种工作？", ("全职", "兼职", "还没想好")),
    "has_ebike": ("有可用的电动车吗？", ("有车", "暂无", "不确定")),
    "start_text": ("最快什么时候能到岗？", ("三天内", "下周", "下个月")),
    "experience_text": ("以前送过外卖或快递吗？", ("第一次做", "半年以内", "半年以上")),
}
CHOICES = {k: list(v[1]) for k, v in FIELDS.items()}
JOBS = dict(zip(CHOICES["job_type"], ("fulltime", "parttime", "undecided"), strict=True))
BIKES = dict(zip(CHOICES["has_ebike"], (True, False, None), strict=True))
PURPOSE = "仅用于演示报名、政策咨询和预约。不会用于录用决策。"
POLICY = {
    "车": (
        "车辆要求",
        "第 2 条",
        "没有自备电动车也可登记意向。面谈时请核实车辆来源、费用和保险，不要提前转账。",
    ),
    "钱": (
        "报酬说明",
        "第 5 条",
        "结算取决于所在站点、时段和实际接单情况。没有保底金额，请在面谈时确认计价规则和结算周期。",
    ),
    "带": (
        "到站准备",
        "第 3 条",
        "提前约 10 分钟到前台，出示本页预约凭证即可。无需在聊天里上传证件或照片。",
    ),
    "时": ("面谈时间", "第 4 条", "只展示站内开放的时段。确认后仍可在凭证页改约或取消。"),
}


def now():
    return datetime.now(timezone.utc)


def begin(form, at):
    if (
        not form.accepted
        or form.consent_version != VERSION
        or abs((form.consent_at - at).total_seconds()) > 300
    ):
        raise Fault(422, "CONSENT_REQUIRED", "请核对设备时间并重新阅读当前版本的告知。")
    if re.search(r"\d{6}", form.source_channel):
        raise Fault(422, "BAD_CHANNEL", "请使用公开渠道码。")
    candidate = Candidate(
        id=uuid4(),
        source_channel=form.source_channel,
        status="collecting",
        consent_at=form.consent_at,
        consent_version=VERSION,
        retention_until=at + timedelta(hours=24),
        created_at=at,
        updated_at=at,
    )
    return dict(
        candidate=candidate.model_dump(mode="json"),
        display={},
        history=[],
        booking=None,
        mode="collect",
        actions=[],
    )


def progress(data):
    fields = [k for k in FIELDS if k in data["display"]]
    return dict(fields=fields, done=len(fields), total=7)


def next_input(data):
    return next((k for k in FIELDS if k not in data["display"]), None)


def prompt(data):
    if data["mode"] == "minor":
        return "当前年龄未满 18 周岁，报名到这里结束。已清除填过的内容。", []
    if data["mode"] == "handoff":
        return "已登记转人工请求。演示环境没有真实客服，点击模拟专线查看接待流程。", []
    if data["mode"] == "booked":
        return "面谈时间已保留，可随时查看凭证。", []
    k = next_input(data)
    if k is None:
        return "七项已填好。可以先问政策，或直接选一个站点。", []
    return FIELDS[k]


def view(sid, ver, data):
    question, quick = prompt(data)
    return {
        **data,
        "session_id": str(sid),
        "version": ver,
        "progress": progress(data),
        "question": question,
        "quick_replies": list(quick),
        "choices": CHOICES,
    }


def add(data, text, reply, card=None):
    history = data["history"]
    history.extend((dict(side="rider", text=text), dict(side="agent", text=reply, policy=card)))
    del history[:-18]


def parse(field, text, at):
    if field == "birth_ym":
        m = re.fullmatch(r"(\d{4})[-年./](\d{1,2})月?", text)
        if m:
            y, mo = map(int, m.groups())
            here = at.astimezone(CST)
            months = (here.year - y) * 12 + here.month - mo
            if 1900 <= y and 1 <= mo <= 12 and months >= 0:
                return f"{y:04}-{mo:02}", months
    elif text in CHOICES[field]:
        return text, None
    raise Fault(
        422, "FIXTURES_ONLY", "请用下方演示选项，出生年月填 YYYY-MM。请勿输入真实个人信息。"
    )


def assign(data, field, text, at):
    if data["mode"] in ("minor", "handoff"):
        raise Fault(409, "ENDED", "当前演示已转人工或结束。")
    label, months = parse(field, text, at)
    c = data["candidate"]
    events = ["candidate.updated"]
    if months is not None and months < 18 * 12:
        if data["booking"]:
            events.insert(0, "booking.cancelled")
        data.update(mode="minor", actions=["end_minor"], history=[], display={}, booking=None)
        for k in FIELDS:
            c[k] = None
        c.update(status="new", station_id=None)
        return events
    value = label
    if field == "name_token":
        value = "sample_" + str(uuid4())
    if field == "job_type":
        value = JOBS[label]
    if field == "has_ebike":
        value = BIKES[label]
    data["display"][field] = label
    c[field] = value
    if next_input(data) is None and data["mode"] == "collect":
        data.update(mode="ready", actions=["show_stations"])
        c.update(status="complete")
        events.append("candidate.completed")
    return events


def human(data):
    if data["mode"] == "minor":
        raise Fault(409, "ENDED", "报名已结束，可通过演示专线咨询。")
    if data["mode"] == "handoff":
        return []
    data.update(mode="handoff", actions=["handoff"])
    data["candidate"]["status"] = "handoff"
    add(data, "转人工", "已在本地队列登记。演示不会发送给真实招聘人员。")
    return ["handoff.requested"]


def ask(data, text, at):
    if data["mode"] in ("minor", "handoff"):
        raise Fault(409, "ENDED", "这次报名对话已结束。")
    data["actions"] = []
    if text == "转人工":
        return human(data)
    if "?" in text or "？" in text or text.startswith("咨询"):
        topic = next(
            (
                k
                for k, terms in [
                    ("钱", ("钱", "薪", "工资", "收入", "报酬")),
                    ("车", "车租"),
                    ("带", ("带", "准备", "材料")),
                    ("时", ("时间", "改约", "时段")),
                ]
                if any(t in text for t in terms)
            ),
            None,
        )
        if not topic:
            add(data, "其他政策咨询", "演示资料中没有这项规定。请转人工确认。")
            return []
        title, number, answer = POLICY[topic]
        add(
            data,
            "咨询 · " + title,
            "示例政策",
            dict(
                title="栖河站服务手册",
                article=number,
                version="演示版 2.1",
                answer=answer,
                disclaimer="仅供流程演示，实际以站点书面说明为准。",
            ),
        )
        return []
    k = next_input(data)
    if not k:
        raise Fault(422, "QUESTION", "七项已填好。可选站点，或输入带问号的政策问题。")
    events = assign(data, k, text, at)
    if data["mode"] != "minor":
        label = data["display"][k]
        add(data, label, prompt(data)[0])
    return events


def correct(data, field, text, at):
    if field not in data["display"]:
        raise Fault(422, "UNANSWERED", "请先在对话中补全这一项。")
    data["actions"] = []
    events = assign(data, field, text, at)
    data["history"] = []
    if data["mode"] != "minor":
        data["history"].append(dict(side="agent", text="更正已保存。旧对话已清空。"))
    return events


def stations(at):
    day = at.astimezone(CST) + timedelta(days=1)
    rows = []
    for n, (name, road, distance, quota, turn) in enumerate(
        [
            (
                "栖河东站",
                "栖河街道 · 风铃里 2 号院",
                0.8,
                8,
                "沿绿道向东走 180 米，在蓝色雨棚处左转。",
            ),
            (
                "白塔南站",
                "白塔街道 · 松果巷 8 号",
                1.6,
                5,
                "从广场南口进入，沿松果巷步行到橙色路牌。",
            ),
            (
                "云港西站",
                "云港街道 · 云帆路 6 号",
                3.2,
                3,
                "走过河边栈桥，从入口西侧的车棚旁进入。",
            ),
        ],
        1,
    ):
        base = day.replace(hour=9, minute=0, second=0, microsecond=0)
        rows.append(
            dict(
                id=f"00000000-0000-4000-a000-00000000000{n}",
                name=name,
                lat=0.02 * n,
                lng=0.01 * n,
                open_quota=quota,
                distance_km=distance,
                address=road,
                virtual_line=f"DEMO-0{n}",
                directions=[turn, "找到白色服务台，出示本页的预约时间。"],
                slots=[
                    (base + timedelta(minutes=m + 30 * n)).isoformat() for m in (0, 210, 360, 1440)
                ],
            )
        )
    return rows


def resume(data):
    if data["mode"] != "handoff":
        raise Fault(409, "NOT_PAUSED", "当前对话未暂停。")
    mode = "booked" if data["booking"] else "ready" if not next_input(data) else "collect"
    data.update(mode=mode, actions=[])
    data["candidate"]["status"] = {
        "booked": "booked",
        "ready": "complete",
        "collect": "collecting",
    }[mode]
    add(data, "返回助手", prompt(data)[0])
    return ["candidate.updated"]
