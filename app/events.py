"""Local, signed outbox contract. No caller-provided targets. No answer values."""

import asyncio
import hmac
import http.client
import json
import logging
import time
from uuid import UUID

from .models import Fault
from .store import secret

PATH = "/api/v1/mock/receipts"


def signature(t, body):
    return "sha256=" + hmac.digest(secret("webhook"), t.encode() + b"." + body, "sha256").hex()


async def receive(pool, t, sig, body):
    if (
        not t.isascii()
        or not t.isdigit()
        or len(t) != 10
        or abs(int(t) - time.time()) > 300
        or not sig.isascii()
        or not hmac.compare_digest(sig, signature(t, body))
    ):
        raise Fault(401, "BAD_SIGNATURE", "签名或时间无效。")
    try:
        eid = UUID(json.loads(body)["event_id"])
    except (KeyError, AttributeError, ValueError, TypeError):
        raise Fault(422, "BAD_EVENT", "事件格式有误。") from None
    # This mock receiver is coupled to the local outbox to let deletion cascade.
    async with pool.acquire() as db, db.transaction():
        ok = await db.fetchval(
            "SELECT EXISTS(SELECT FROM dispatch WHERE id=$1 AND body=$2)", eid, body
        )
        if not ok:
            raise Fault(404, "GONE", "已撤回。")
        await db.execute("INSERT INTO receipts(event) VALUES($1) ON CONFLICT DO NOTHING", eid)
    return {"event_id": str(eid)}


def post(body):
    conn = http.client.HTTPConnection("127.0.0.1", 8080, timeout=2)
    stamp = str(int(time.time()))
    try:
        conn.request(
            "POST",
            PATH,
            body,
            {
                "X-Event-Time": stamp,
                "X-Signature": signature(stamp, body),
                "Content-Type": "application/json",
            },
        )
        response = conn.getresponse()
        return (
            response.status == 200
            and json.loads(response.read(200))["event_id"] == json.loads(body)["event_id"]
        )
    finally:
        conn.close()


async def relay(pool):
    cycles = 0
    while True:
        await asyncio.sleep(0.25)
        try:
            if cycles % 60 == 0:
                await pool.execute("DELETE FROM rider WHERE expires<=now()")
            cycles += 1
            row = await pool.fetchrow(
                "SELECT * FROM dispatch WHERE sent IS NULL AND due<=now() ORDER BY created LIMIT 1"
            )
            if not row:
                continue
            try:
                ok = await asyncio.to_thread(post, row["body"])
            except (ValueError, KeyError, OSError, http.client.HTTPException):
                ok = False
            await pool.execute(
                "UPDATE dispatch SET attempts=attempts+1, sent=CASE WHEN $2 THEN now() ELSE NULL END, due=now()+$3::int*interval '1 second' WHERE id=$1",
                row["id"],
                ok,
                min(90, 2 ** min(7, row["attempts"])),
            )
        except Exception:
            logging.warning("local event queue will retry")
