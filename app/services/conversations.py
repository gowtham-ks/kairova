from app.database.engine import connect


def make_title(text: str, limit: int = 60) -> str:
    title = " ".join(text.split())
    if len(title) > limit:
        title = title[: limit - 1].rstrip() + "…"
    return title or "New conversation"


async def create(title: str = "New conversation") -> dict:
    async with connect() as db:
        cursor = await db.execute("INSERT INTO conversations (title) VALUES (?)", (title,))
        await db.commit()
        new_id = cursor.lastrowid
    return await get(new_id)


async def list_all(limit: int, offset: int, query: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM conversations c", []
    if query:
        q = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql += (" WHERE c.title LIKE ? ESCAPE '\\' OR EXISTS (SELECT 1 FROM messages m"
                " WHERE m.conversation_id = c.id AND m.content LIKE ? ESCAPE '\\')")
        args = [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY c.updated_at DESC, c.id DESC LIMIT ? OFFSET ?"
    async with connect() as db:
        async with db.execute(sql, [*args, limit, offset]) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def get(conversation_id: int) -> dict | None:
    async with connect() as db:
        async with db.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)) as cursor:
            row = await cursor.fetchone()
        return dict(row) if row else None


async def messages(conversation_id: int) -> list[dict]:
    async with connect() as db:
        async with db.execute(
            "SELECT id, role, content, created_at FROM messages"
            " WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def rename(conversation_id: int, title: str) -> dict | None:
    async with connect() as db:
        await db.execute(
            "UPDATE conversations SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (title, conversation_id),
        )
        await db.commit()
    return await get(conversation_id)


async def delete(conversation_id: int) -> bool:
    async with connect() as db:
        cursor = await db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        await db.commit()
        return cursor.rowcount > 0


async def add_messages(conversation_id: int, items: list[dict]) -> None:
    async with connect() as db:
        await db.executemany(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            [(conversation_id, m["role"], m["content"]) for m in items],
        )
        await db.execute(
            "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conversation_id,),
        )
        await db.commit()


def trim_context(history: list[dict], max_chars: int) -> list[dict]:
    """Keep system messages plus the newest turns that fit the budget."""
    system = [m for m in history if m["role"] == "system"]
    used = sum(len(m["content"]) for m in system)
    kept = []
    for m in reversed([m for m in history if m["role"] != "system"]):
        used += len(m["content"])
        if kept and used > max_chars:
            break
        kept.append(m)
    kept.reverse()
    while len(kept) > 1 and kept[0]["role"] == "assistant":
        kept.pop(0)
    return [{"role": m["role"], "content": m["content"]} for m in system + kept]
