"""Exercise a running, isolated compose service over real HTTP (inside app)."""

import asyncio
import http.client
import json
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from uuid import uuid4

import asyncpg

from app import guide, store
from app.models import VERSION

ANSWERS = ["小青桔", "1997-10", "栖河街道", "兼职", "不确定", "三天内", "第一次做"]
ROOT = "/api/v1"


def request(path, method="GET", form=None, cookie=None, rev=None, op=None, **additional):
    headers = {"Content-Type": "application/json"}
    if cookie:
        headers["Cookie"] = cookie
    if rev:
        headers.update({"X-Revision": str(rev), "Idempotency-Key": str(op or uuid4())})
    headers.update(additional)
    c = http.client.HTTPConnection("127.0.0.1", 8080, timeout=8)
    try:
        c.request(
            method,
            ROOT + path,
            None if form is None else json.dumps(form, ensure_ascii=False).encode(),
            headers,
        )
        r = c.getresponse()
        b = r.read()
        return r.status, json.loads(b), {k.lower(): v for k, v in r.getheaders()}
    finally:
        c.close()


def consent(**kw):
    return dict(
        dict(
            accepted=True,
            source_channel="qr-river",
            consent_version=VERSION,
            consent_at=guide.now().isoformat(),
        ),
        **kw,
    )


async def count(sid):
    db = await asyncpg.connect(password=store.secret("db").decode(), command_timeout=5)
    try:
        ev = await db.fetch(
            "SELECT id,body, sent IS NOT NULL AS sent FROM dispatch WHERE sid=$1", sid
        )
        n = await db.fetchval("SELECT count(*) FROM rider WHERE id=$1", sid)
        num = await db.fetchval(
            "SELECT count(*) FROM receipts JOIN dispatch ON receipts.event=dispatch.id WHERE sid=$1",
            sid,
        )
        return n, [json.loads(row["body"]) for row in ev], num
    finally:
        await db.close()


async def expire(sid):
    db = await asyncpg.connect(password=store.secret("db").decode())
    try:
        await db.execute("UPDATE rider SET expires=now()-interval '1 second' WHERE id=$1", sid)
    finally:
        await db.close()


class App(unittest.TestCase):
    def start(self):
        f = consent()
        s, out, headers = request("/agent/sessions", "POST", f)
        self.assertEqual((s, set(out)), (200, {"session_id"}))
        self.assertIn("HttpOnly", headers["set-cookie"])
        self.assertIn("SameSite=strict", headers["set-cookie"])
        cookie = headers["set-cookie"].split(";")[0]
        self.addCleanup(request, "/me", "DELETE", None, cookie)
        self.cookie = cookie
        self.sid = out["session_id"]
        self.url = "/agent/sessions/" + self.sid + "/messages"
        me = self.me()
        self.assertEqual(me["candidate"]["consent_version"], VERSION)
        self.assertEqual(
            datetime.fromisoformat(me["candidate"]["consent_at"]),
            datetime.fromisoformat(f["consent_at"]),
        )
        return self.cookie

    def call(self, url, method="GET", form=None, rev=None, code=200, op=None):
        s, v, h = request(url, method, form, self.cookie, rev, op)
        self.assertEqual(s, code, (url, s, v.get("code") if isinstance(v, dict) else "list"))
        self.assertEqual(h["cache-control"], "no-store")
        if code >= 400:
            self.assertEqual(set(v), {"code", "message"})
        return v

    def me(self):
        return self.call("/me")

    def say(self, text):
        out = self.call(self.url, "POST", dict(text=text), self.me()["version"])
        self.assertEqual(set(out), {"reply", "progress", "actions", "quick_replies"})
        self.assertTrue(
            set(out["actions"])
            <= set(("handoff", "end_minor", "show_stations", "booking_confirmed"))
        )
        return out

    def fill(self):
        for n, text in enumerate(ANSWERS, 1):
            out = self.say(text)
            self.assertEqual(out["progress"], dict(done=n, total=7, fields=list(guide.FIELDS)[:n]))
        self.assertEqual(out["actions"], ["show_stations"])
        c = self.me()["candidate"]
        self.assertEqual(
            (c["job_type"], c["has_ebike"], c["source_channel"]), ("parttime", None, "qr-river")
        )
        self.assertTrue(c["name_token"].startswith("sample_"))
        self.assertIsNone(c["phone_token"])
        return self.me()

    def slots(self):
        return [
            dict(station_id=row["id"], slot_start=row["slots"][0]) for row in self.call("/stations")
        ]

    def test_openapi_and_live_backing_services(self):
        s, data, _ = request("/openapi.json")
        self.assertEqual(s, 200)
        self.assertIn(ROOT + "/agent/sessions/{session_id}/messages", data["paths"])
        self.assertEqual(request("/ready")[1], dict(postgres=True, valkey=True))
        self.assertEqual(request("/continuity")[1], None)
        self.assertEqual(request("/me")[0], 401)

    def test_consent_refusal_stale_clock_and_bad_channel(self):
        for kw in [
            dict(accepted=False),
            dict(accepted="true"),
            dict(consent_version="old"),
            dict(source_channel="q1234567"),
            dict(consent_at="2000-01-01T00:00:00Z"),
        ]:
            s, v, h = request("/agent/sessions", "POST", consent(**kw))
            self.assertEqual((s, set(v)), (422, {"message", "code"}))
            self.assertNotIn("set-cookie", h)
        s, v, h = request("/agent/sessions", "POST", consent(), Origin="https://invalid.example")
        self.assertEqual(s, 403)

    def test_recovery_after_new_http_connection(self):
        self.start()
        self.say(ANSWERS[0])
        self.assertEqual(self.me(), self.call("/continuity"))
        self.assertEqual(self.call("/agent/sessions", "POST", consent())["session_id"], self.sid)

    def test_seven_answers_policy_and_booking_round_trip(self):
        self.start()
        self.call("/stations", code=403)
        self.fill()
        msg = self.say("收入怎么算？")
        self.assertEqual(msg["progress"]["done"], 7)
        p = self.me()["history"][-1]["policy"]
        self.assertTrue(all(p[k] for k in ["title", "article", "version", "disclaimer", "answer"]))
        a, b, *_ = self.slots()
        booked = self.call("/bookings", "POST", a, self.me()["version"])
        self.assertEqual(booked["actions"], ["booking_confirmed"])
        path = "/bookings/" + booked["booking"]["id"]
        self.call(path, "PUT", a, booked["version"], 422)
        self.call(path, "PUT", dict(b, slot_start="2000-01-01T00:00:00Z"), booked["version"], 409)
        self.assertEqual(self.me()["booking"], booked["booking"])
        new = self.call(path, "PUT", b, booked["version"])
        self.assertNotEqual(new["booking"]["id"], booked["booking"]["id"])
        self.call(path, "DELETE", rev=new["version"], code=409)
        out = self.call("/bookings/" + new["booking"]["id"], "DELETE", rev=new["version"])
        self.assertIsNone(out["booking"])
        self.assertEqual(out["mode"], "ready")
        self.assertIsNone(out["candidate"]["station_id"])

    def test_policy_topics_are_distinct(self):
        self.start()
        for question, clause, marker in [
            ("没车可以报名吗？", "第 2 条", "电动车"),
            ("收入怎么算？", "第 5 条", "结算"),
            ("到站带什么？", "第 3 条", "前台"),
            ("面谈时间能改吗？", "第 4 条", "改约"),
        ]:
            msg = self.say(question)
            self.assertIn(marker, msg["reply"])
            self.assertEqual(self.me()["history"][-1]["policy"]["article"], clause)
            self.assertEqual(msg["progress"]["done"], 0)

    def test_unknown_policy_does_not_guess_or_advance(self):
        self.start()
        m = self.say("未知问题？")
        self.assertEqual(m["progress"]["done"], 0)
        self.assertIn("人工", m["reply"])

    def test_request_key_replay_does_not_duplicate(self):
        self.start()
        key = uuid4()

        def repeat(_):
            return self.call(self.url, "POST", {"text": ANSWERS[0]}, 1, op=key)

        with ThreadPoolExecutor(3) as ex:
            outs = list(ex.map(repeat, range(3)))
        self.assertEqual(outs[0], outs[-1])
        self.assertEqual(self.me()["version"], 2)
        self.assertEqual(len(self.me()["history"]), 2)

    def test_stale_mutation_rejected_across_tabs(self):
        self.start()
        self.say(ANSWERS[0])
        self.call(self.url, "POST", {"text": ANSWERS[1]}, 1, 409)
        self.assertEqual(self.me()["progress"]["done"], 1)

    def test_identity_scope_and_server_side_redaction(self):
        first = self.start()
        path = self.url
        self.start()
        self.call(path, "POST", {"text": ANSWERS[0]}, 1, 404)
        v = self.call(self.url, "POST", {"text": "DO_NOT_KEEP_TEST_123456"}, 1, 422)
        self.assertNotIn("DO_NOT_KEEP", repr(v) + repr(self.me()))
        self.assertNotEqual(self.cookie, first)

    def test_underage_stops_and_clears(self):
        self.start()
        self.say(ANSWERS[0])
        year = guide.now().astimezone(guide.CST).year
        msg = self.say(f"{year - 15}-01")
        self.assertEqual(msg["actions"], ["end_minor"])
        self.assertEqual(self.me()["display"], {})
        self.assertIsNone(self.me()["candidate"]["name_token"])
        self.call("/stations", code=403)
        self.call(self.url, "POST", {"text": "2001-03"}, 3, 409)

    def test_rights_correct_preview_export_withdraw(self):
        self.start()
        self.fill()
        self.call("/me", "PATCH", {"field": "area_text", "value": "云港街道"}, 8)
        copy = self.call("/me/export")
        self.assertEqual(copy["candidate"]["area_text"], "云港街道")
        self.assertNotIn("栖河街道", repr(copy))
        self.assertEqual(self.me()["history"][0]["side"], "agent")
        self.call("/me", "DELETE")
        self.call("/me", "DELETE")
        self.call("/me/export", code=401)
        self.assertEqual(asyncio.run(count(self.sid)), (0, [], 0))

    def test_paused_agent_and_resume(self):
        self.start()
        self.say(ANSWERS[0])
        state = self.call("/me/handoff", "POST", {}, 2)
        self.assertEqual(state["actions"], ["handoff"])
        self.call(self.url, "POST", {"text": ANSWERS[1]}, 3, 409)
        new = self.call("/me/resume", "POST", {}, 3)
        self.assertEqual(new["progress"]["done"], 1)

    def test_expiry(self):
        self.start()
        asyncio.run(expire(self.sid))
        self.call("/me", code=401)
        self.assertIsNone(self.call("/continuity"))

    def test_signed_events_and_database_erasure(self):
        self.start()
        self.say(ANSWERS[0])
        for _ in range(85):
            n, items, ack = asyncio.run(count(self.sid))
            if ack == 2:
                break
            time.sleep(0.25)
        self.assertEqual((n, ack, len(items)), (1, 2, 2))
        self.assertEqual(set(t["event"] for t in items), {"candidate.created", "candidate.updated"})
        self.assertNotIn(ANSWERS[0], repr(items))
        self.call("/mock/receipts", "POST", {}, code=401)
        self.call("/me", "DELETE")
        self.assertEqual(asyncio.run(count(self.sid)), (0, [], 0))
