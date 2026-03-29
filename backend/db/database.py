"""
SQLite deal storage using aiosqlite.
Deals are stored as JSON blobs with a small metadata index.
"""
from __future__ import annotations
import json
import uuid
import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).parent / "deals.db"


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS deals (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL DEFAULT '',
                deal_type   TEXT NOT NULL,
                location    TEXT NOT NULL DEFAULT '',
                updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
                data        TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS snapshots (
                id          TEXT PRIMARY KEY,
                deal_id     TEXT NOT NULL,
                name        TEXT NOT NULL,
                deal_json   TEXT NOT NULL,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.commit()


# ── Snapshots ─────────────────────────────────────────────────────────────────

async def list_snapshots(deal_id: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, deal_id, name, created_at FROM snapshots WHERE deal_id = ? ORDER BY created_at DESC",
            (deal_id,),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def create_snapshot(deal_id: str, name: str, data: dict) -> dict:
    snap_id = str(uuid.uuid4())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO snapshots (id, deal_id, name, deal_json) VALUES (?, ?, ?, ?)",
            (snap_id, deal_id, name, json.dumps(data)),
        )
        await db.commit()
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, deal_id, name, created_at FROM snapshots WHERE id = ?", (snap_id,)
        ) as cur:
            row = await cur.fetchone()
    return dict(row)


async def get_snapshot(snap_id: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT deal_json FROM snapshots WHERE id = ?", (snap_id,)
        ) as cur:
            row = await cur.fetchone()
    if row is None:
        return None
    return json.loads(row["deal_json"])


async def delete_snapshot(snap_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("DELETE FROM snapshots WHERE id = ?", (snap_id,))
        await db.commit()
        return cur.rowcount > 0


async def list_deals() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, name, deal_type, location, updated_at FROM deals ORDER BY updated_at DESC"
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def get_deal(deal_id: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT data FROM deals WHERE id = ?", (deal_id,)) as cur:
            row = await cur.fetchone()
    if row is None:
        return None
    return json.loads(row["data"])


async def upsert_deal(deal_dict: dict) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO deals (id, name, deal_type, location, updated_at, data)
            VALUES (?, ?, ?, ?, datetime('now'), ?)
            ON CONFLICT(id) DO UPDATE SET
                name       = excluded.name,
                deal_type  = excluded.deal_type,
                location   = excluded.location,
                updated_at = excluded.updated_at,
                data       = excluded.data
        """, (
            deal_dict["id"],
            deal_dict.get("name", ""),
            deal_dict.get("dealType", ""),
            deal_dict.get("location", ""),
            json.dumps(deal_dict),
        ))
        await db.commit()


async def delete_deal(deal_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("DELETE FROM deals WHERE id = ?", (deal_id,))
        await db.commit()
        return cur.rowcount > 0
