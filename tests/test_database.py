import asyncio
import os
import tempfile

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_PATH"] = f"{tmp.name}/test.db"
os.environ["AUTH_ENABLED"] = "false"
os.environ["BACKUP_DIR"] = f"{tmp.name}/backups"
os.environ["GOOGLE_CONFIG_DIR"] = f"{tmp.name}/google"

import aiosqlite

from app.database.engine import connect, initialize_database


async def count(db, sql):
    async with db.execute(sql) as cursor:
        return (await cursor.fetchone())[0]


async def main():
    await initialize_database()
    await initialize_database()  # must be safe to run twice

    async with connect() as db:
        cid = (await db.execute("INSERT INTO conversations DEFAULT VALUES")).lastrowid
        await db.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'user', 'hi')",
            (cid,),
        )
        await db.execute(
            "INSERT INTO memories (content, source_conversation_id) VALUES ('likes Python', ?)",
            (cid,),
        )
        await db.execute("DELETE FROM conversations WHERE id = ?", (cid,))

        assert await count(db, "SELECT COUNT(*) FROM messages") == 0
        assert await count(db, "SELECT COUNT(*) FROM memories WHERE source_conversation_id IS NULL") == 1

        try:
            await db.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (999, 'user', 'x')"
            )
        except aiosqlite.IntegrityError:
            pass
        else:
            raise AssertionError("orphan message was accepted")

    print("database tests passed")


asyncio.run(main())
