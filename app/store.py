"""The mock keeps one expiring source of truth. Valkey only holds public schedules."""

import hashlib
import json
import os
import re
import secrets
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import asyncpg
from redis.exceptions import RedisError

from .guide import CST, begin, now, stations, view
from .models import Booking, Fault

SCHEMA = """
CREATE TABLE IF NOT EXISTS rider (
 id uuid PRIMARY KEY, credential bytea NOT NULL UNIQUE, expires timestamptz NOT NULL,
 state jsonb NOT NULL, rev int NOT NULL DEFAULT 1, op uuid, operation text
);
CREATE INDEX IF NOT EXISTS expiry ON rider(expires);
CREATE TABLE IF NOT EXISTS dispatch (
 id uuid PRIMARY KEY, sid uuid REFERENCES rider(id) ON DELETE CASCADE,
 body bytea NOT NULL, created timestamptz NOT NULL DEFAULT now(),
 sent timestamptz, attempts int NOT NULL DEFAULT 0, due timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS receipts (
 event uuid PRIMARY KEY REFERENCES dispatch(id) ON DELETE CASCADE,
 received timestamptz NOT NULL DEFAULT now()
);
"""


def secret(k):
    if k not in ("db", "webhook"):
        raise ValueError("Invalid secret")
    return (Path(os.getenv("RUNTIME", "/runtime")) / k).read_bytes().strip()


def digest(key):
    if not key or not re.fullmatch("[A-Za-z0-9_-]{43}", key):
        raise Fault(401, "SESSION_EXPIRED", "会话已结束或过期，请重新开始。")
    return hashlib.sha256(key.encode()).digest()


async def open_pool():
    async def init(c):
        await c.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")

    pool = await asyncpg.create_pool(
        password=secret("db").decode(),
        min_size=1,
        max_size=10,
        command_timeout=8,
        init=init,
        server_settings={"timezone": "UTC"},
    )
    async with pool.acquire() as db, db.transaction():
        await db.execute("SELECT pg_advisory_xact_lock(710194)")
        await db.execute(SCHEMA)
        await db.execute("DELETE FROM rider WHERE expires<=now()")
    return pool


async def events(db, sid, state, kinds):
    for kind in kinds:
        eid = uuid4()
        data = {"event_id": str(eid), "event": kind, "candidate_id": state["candidate"]["id"]}
        body = json.dumps(data, separators=(",", ":"), sort_keys=True).encode()
        await db.execute("INSERT INTO dispatch(id,sid,body) VALUES ($1,$2,$3)", eid, sid, body)


async def start(pool, form, token):
    now_time = now()
    state = begin(form, now_time)
    sid = uuid4()
    key = secrets.token_urlsafe(32)
    async with pool.acquire() as db, db.transaction():
        if token and re.fullmatch("[A-Za-z0-9_-]{43}", token):
            live = await db.fetchval(
                "SELECT id FROM rider WHERE credential=$1 AND expires>now()", digest(token)
            )
            if live:
                return live, None
        await db.execute(
            "INSERT INTO rider(id,credential,expires,state) VALUES ($1,$2,$3,$4)",
            sid,
            digest(key),
            datetime.fromisoformat(state["candidate"]["retention_until"]),
            state,
        )
        await events(db, sid, state, ["candidate.created"])
    return sid, key


async def user(db, token, lock=False):
    row = await db.fetchrow(
        "SELECT * FROM rider WHERE credential=$1 AND expires>now()"
        + (" FOR UPDATE" if lock else ""),
        digest(token),
    )
    if not row:
        raise Fault(401, "SESSION_EXPIRED", "会话已结束或过期，请重新开始。")
    return row


async def current(pool, token):
    async with pool.acquire() as db:
        row = await user(db, token)
        return view(row["id"], row["rev"], row["state"])


async def change(pool, token, rev, op, operation, mutation, sid=None):
    async with pool.acquire() as db, db.transaction():
        row = await user(db, token, True)
        if sid and row["id"] != sid:
            raise Fault(404, "SESSION_NOT_FOUND", "当前会话不可用。")
        if row["op"] == op and row["operation"] == operation:
            return view(row["id"], row["rev"], row["state"])
        if row["rev"] != rev or row["op"] == op:
            raise Fault(409, "STALE", "另一页面刚修改了记录。已为你更新，请重新确认。")
        state = row["state"]
        dt = now()
        kinds = mutation(state, dt)
        state["candidate"]["updated_at"] = dt.isoformat()
        if state["mode"] == "minor":
            await db.execute("DELETE FROM dispatch WHERE sid=$1", row["id"])
        await events(db, row["id"], state, kinds)
        await db.execute(
            "UPDATE rider SET rev=rev+1,state=$2,op=$3,operation=$4 WHERE id=$1",
            row["id"],
            state,
            op,
            operation,
        )
        return view(row["id"], rev + 1, state)


async def forget(pool, token):
    # Repeating an interrupted delete also succeeds. No tombstone identifying a rider.
    if token and re.fullmatch("[A-Za-z0-9_-]{43}", token):
        await pool.execute("DELETE FROM rider WHERE credential=$1", digest(token))


async def public_slots(cache, at):
    key = "public:stations:v1:" + str(at.astimezone(CST).date())
    try:
        value = await cache.get(key)
        if value:
            return json.loads(value)
        catalog = stations(at)
        await cache.setex(key, 900, json.dumps(catalog))
        return catalog
    except (OSError, ValueError, TimeoutError, RedisError):
        return stations(at)


def reserve(state, at, slot=None, booking_id=None):
    current = state["booking"]
    candidate = state["candidate"]
    if (
        state["mode"] not in ("ready", "booked")
        or (booking_id is None) != (current is None)
        or current
        and current["id"] != str(booking_id)
    ):
        raise Fault(409, "BOOKING_CONFLICT", "请先检查最新的预约状态。")
    state["actions"] = []
    if slot is None:
        state.update(mode="ready", booking=None, actions=["show_stations"])
        candidate.update(status="complete", station_id=None)
        return ["booking.cancelled"]
    if not any(
        str(slot.station_id) == x["id"]
        and slot.slot_start in [datetime.fromisoformat(s) for s in x["slots"]]
        for x in stations(at)
    ):
        raise Fault(409, "SLOT_GONE", "时段已失效，请重新选择。")
    if (
        current
        and current["station_id"] == str(slot.station_id)
        and datetime.fromisoformat(current["slot_start"]) == slot.slot_start
    ):
        raise Fault(422, "UNCHANGED", "请另选一个时间或站点。")
    booking = Booking(
        id=uuid4(),
        station_id=slot.station_id,
        candidate_id=candidate["id"],
        slot_start=slot.slot_start,
        status="booked",
    )
    state.update(
        mode="booked", booking=booking.model_dump(mode="json"), actions=["booking_confirmed"]
    )
    candidate.update(status="booked", station_id=str(slot.station_id))
    return (["booking.cancelled"] if current else []) + ["booking.created"]
