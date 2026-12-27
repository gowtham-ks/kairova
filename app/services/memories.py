import re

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


def words(text: str) -> set[str]:
    return set(re.findall(r"\w{3,}", text.lower()))


async def relevant(message: str, max_chars: int) -> list[str]:
    async with connect() as db:
        async with db.execute(
            "SELECT content FROM memories WHERE expires_at IS NULL"
            " OR expires_at > CURRENT_TIMESTAMP ORDER BY updated_at DESC, id DESC"
        ) as cursor:
            items = [row["content"] for row in await cursor.fetchall()]
    wanted = words(message)
    items.sort(key=lambda item: -len(wanted & words(item)))
    picked, used = [], 0
    for item in items:
        if used + len(item) <= max_chars:
            picked.append(item)
            used += len(item)
    return picked


def prompt(items: list[str]) -> str:
    if not items:
        return ""
    return ("Facts the user saved about themselves. Use them only when relevant:\n"
            + "\n".join(f"- {item}" for item in items))


def inject(context: list[dict], block: str) -> list[dict]:
    if not block:
        return context
    if context and context[0]["role"] == "system":
        first = {"role": "system", "content": f"{context[0]['content']}\n\n{block}"}
        return [first, *context[1:]]
    return [{"role": "system", "content": block}, *context]
