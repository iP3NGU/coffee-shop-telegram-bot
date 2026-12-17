from pathlib import Path

import aiosqlite

ORDERS_DB = Path(__file__).parent / "orders.db"

async def init_db() -> None:
    async with aiosqlite.connect(ORDERS_DB) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                item TEXT NOT NULL
            )
            """
        )
        await db.commit()

async def add_order(name: str, phone: str, item: str) -> None:
    async with aiosqlite.connect(ORDERS_DB) as db:
        await db.execute(
            "INSERT INTO orders (name, phone, item) VALUES (?, ?, ?)",
            (name, phone, item)
        )
        await db.commit()

async def get_orders() -> list[tuple]:
    async with aiosqlite.connect(ORDERS_DB) as db:
        cursor = await db.execute("SELECT id, name, phone, item FROM orders ORDER BY id ASC")
        return await cursor.fetchall()