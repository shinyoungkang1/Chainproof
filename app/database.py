import aiosqlite
import json
from datetime import datetime, timezone

DB_PATH = "blockchain_lab.db"


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                address TEXT PRIMARY KEY,
                client TEXT NOT NULL,
                freelancer TEXT NOT NULL,
                arbitrator TEXT,
                chain TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'created',
                total_amount TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS milestones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_address TEXT NOT NULL REFERENCES projects(address),
                milestone_index INTEGER NOT NULL,
                description_hash TEXT NOT NULL,
                amount TEXT NOT NULL,
                deadline TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                UNIQUE(project_address, milestone_index)
            );

            CREATE TABLE IF NOT EXISTS deliverables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_address TEXT NOT NULL,
                milestone_index INTEGER NOT NULL,
                file_hash TEXT NOT NULL,
                file_name TEXT,
                file_size INTEGER,
                submitted_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_address TEXT NOT NULL,
                event_type TEXT NOT NULL,
                data TEXT,
                tx_hash TEXT,
                block_number INTEGER,
                timestamp TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS trackers (
                address TEXT PRIMARY KEY,
                company_name TEXT NOT NULL,
                chain TEXT NOT NULL,
                response_time_limit INTEGER NOT NULL,
                resolution_time_limit INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ticket_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tracker_address TEXT NOT NULL REFERENCES trackers(address),
                ticket_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_hash TEXT,
                tx_hash TEXT,
                block_number INTEGER,
                timestamp TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS provenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_hash TEXT NOT NULL UNIQUE,
                file_name TEXT,
                file_size INTEGER,
                creator TEXT,
                chain TEXT NOT NULL,
                tx_hash TEXT,
                block_number INTEGER,
                registered_at TEXT NOT NULL
            );
        """)
        await db.commit()
    finally:
        await db.close()


# --- Projects ---

async def save_project(project: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT OR REPLACE INTO projects
               (address, client, freelancer, arbitrator, chain, status, total_amount, created_at)
               VALUES (:address, :client, :freelancer, :arbitrator, :chain, :status, :total_amount, :created_at)""",
            project,
        )
        await db.commit()
    finally:
        await db.close()


async def get_project(address: str):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM projects WHERE address = ?", (address,))
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_all_projects():
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM projects ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


async def update_project_status(address: str, status: str):
    db = await get_db()
    try:
        await db.execute("UPDATE projects SET status = ? WHERE address = ?", (status, address))
        await db.commit()
    finally:
        await db.close()


# --- Milestones ---

async def save_milestone(milestone: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT OR REPLACE INTO milestones
               (project_address, milestone_index, description_hash, amount, deadline, status)
               VALUES (:project_address, :milestone_index, :description_hash, :amount, :deadline, :status)""",
            milestone,
        )
        await db.commit()
    finally:
        await db.close()


async def get_milestones(project_address: str):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM milestones WHERE project_address = ? ORDER BY milestone_index",
            (project_address,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


async def update_milestone_status(project_address: str, milestone_index: int, status: str):
    db = await get_db()
    try:
        await db.execute(
            "UPDATE milestones SET status = ? WHERE project_address = ? AND milestone_index = ?",
            (status, project_address, milestone_index),
        )
        await db.commit()
    finally:
        await db.close()


# --- Deliverables ---

async def save_deliverable(deliverable: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO deliverables
               (project_address, milestone_index, file_hash, file_name, file_size, submitted_at)
               VALUES (:project_address, :milestone_index, :file_hash, :file_name, :file_size, :submitted_at)""",
            deliverable,
        )
        await db.commit()
    finally:
        await db.close()


async def get_deliverables(project_address: str, milestone_index: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM deliverables WHERE project_address = ? AND milestone_index = ? ORDER BY submitted_at",
            (project_address, milestone_index),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


# --- Events ---

async def save_event(event: dict):
    db = await get_db()
    try:
        if "data" in event and isinstance(event["data"], dict):
            event = {**event, "data": json.dumps(event["data"])}
        await db.execute(
            """INSERT INTO events
               (project_address, event_type, data, tx_hash, block_number, timestamp)
               VALUES (:project_address, :event_type, :data, :tx_hash, :block_number, :timestamp)""",
            event,
        )
        await db.commit()
    finally:
        await db.close()


async def get_events(project_address: str):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM events WHERE project_address = ? ORDER BY timestamp",
            (project_address,),
        )
        rows = await cursor.fetchall()
        results = []
        for r in rows:
            d = dict(r)
            if d.get("data"):
                try:
                    d["data"] = json.loads(d["data"])
                except (json.JSONDecodeError, TypeError):
                    pass
            results.append(d)
        return results
    finally:
        await db.close()


# --- Trackers ---

async def save_tracker(tracker: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT OR REPLACE INTO trackers
               (address, company_name, chain, response_time_limit, resolution_time_limit, created_at)
               VALUES (:address, :company_name, :chain, :response_time_limit, :resolution_time_limit, :created_at)""",
            tracker,
        )
        await db.commit()
    finally:
        await db.close()


async def get_tracker(address: str):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM trackers WHERE address = ?", (address,))
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_all_trackers():
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM trackers ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


# --- Ticket Events ---

async def save_ticket_event(ticket_event: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO ticket_events
               (tracker_address, ticket_id, event_type, event_hash, tx_hash, block_number, timestamp)
               VALUES (:tracker_address, :ticket_id, :event_type, :event_hash, :tx_hash, :block_number, :timestamp)""",
            ticket_event,
        )
        await db.commit()
    finally:
        await db.close()


async def get_ticket_events(tracker_address: str, ticket_id: str = None):
    db = await get_db()
    try:
        if ticket_id:
            cursor = await db.execute(
                "SELECT * FROM ticket_events WHERE tracker_address = ? AND ticket_id = ? ORDER BY timestamp",
                (tracker_address, ticket_id),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM ticket_events WHERE tracker_address = ? ORDER BY timestamp",
                (tracker_address,),
            )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


# --- Provenance Records ---

async def save_provenance_record(record: dict):
    db = await get_db()
    try:
        await db.execute(
            """INSERT OR REPLACE INTO provenance_records
               (file_hash, file_name, file_size, creator, chain, tx_hash, block_number, registered_at)
               VALUES (:file_hash, :file_name, :file_size, :creator, :chain, :tx_hash, :block_number, :registered_at)""",
            record,
        )
        await db.commit()
    finally:
        await db.close()


async def get_provenance_record(file_hash: str):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM provenance_records WHERE file_hash = ?", (file_hash,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


async def get_all_provenance_records():
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM provenance_records ORDER BY registered_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()
