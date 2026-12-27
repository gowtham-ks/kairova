from app.database.engine import connect

EDITABLE = ("content", "category", "expires_at")


async def get(memory_id: int) -> dict | None:
    async with connect() as db:
        async with db.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)) as cursor:
            row = await cursor.fetchone()
        return dict(row) if row else None


async def create(content: str, category: str, expires_at: str | None,
                 source_conversation_id: int | None) -> dict:
    async with connect() as db:
        cursor = await db.execute(
            "INSERT INTO memories (content, category, expires_at, source_conversation_id)"
            " VALUES (?, ?, ?, ?)",
            (content, category, expires_at, source_conversation_id),
        )
        await db.commit()
        new_id = cursor.lastrowid
    return await get(new_id)


async def list_all(limit: int, offset: int, category: str | None = None,
                   query: str | None = None) -> list[dict]:
    where, args = [], []
    if category:
        where.append("category = ?")
        args.append(category)
    if query:
        where.append("instr(lower(content), lower(?)) > 0")
        args.append(query)
    sql = "SELECT * FROM memories"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?"
    async with connect() as db:
        async with db.execute(sql, [*args, limit, offset]) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def update(memory_id: int, changes: dict) -> dict | None:
    columns = [c for c in EDITABLE if c in changes]
    if columns:
        sets = ", ".join(f"{c} = ?" for c in columns)
        async with connect() as db:
            await db.execute(
                f"UPDATE memories SET {sets}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                [*(changes[c] for c in columns), memory_id],
            )
            await db.commit()
    return await get(memory_id)


async def delete(memory_id: int) -> bool:
    async with connect() as db:
        cursor = await db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        await db.commit()
        return cursor.rowcount > 0
