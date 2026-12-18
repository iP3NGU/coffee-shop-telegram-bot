from pathlib import Path

import aiosqlite

ORDERS_DB = Path(__file__).parent / "orders.db"

async def init_db() -> None:
    async with aiosqlite.connect(ORDERS_DB) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                item TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new'
            )
            """
        )
        await db.commit()

async def add_order(user_id: int, name: str, phone: str, item: str) -> int:
    async with aiosqlite.connect(ORDERS_DB) as db:
        cursor = await db.execute(
            "INSERT INTO orders (user_id, name, phone, item) VALUES (?, ?, ?, ?)",
            (user_id, name, phone, item)
        )
        await db.commit()
        return cursor.lastrowid

async def get_orders() -> list[tuple]:
    async with aiosqlite.connect(ORDERS_DB) as db:
        cursor = await db.execute("SELECT id, name, phone, item, status FROM orders ORDER BY id ASC")
        return await cursor.fetchall()

async def update_order_status(order_id: int, status: str) -> None:
    async with aiosqlite.connect(ORDERS_DB) as db:
        await db.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id)
        )
        await db.commit()

async def get_order_user_id(order_id: int) -> int | None:
    async with aiosqlite.connect(ORDERS_DB) as db:
        cursor = await db.execute(
            "SELECT user_id FROM orders WHERE id = ?",
            (order_id,)
        )
        row = await cursor.fetchone()
        if row:
            return row[0]
        else:
            return None
