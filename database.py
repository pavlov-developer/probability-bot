import aiosqlite
import os

class DataBase:
    def __init__(self, db_path: str = None):
        if db_path is None:
            data_dir = "/data" if os.path.isdir("/data") else "."
            db_path = os.path.join(data_dir, "bot_database.db")

        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        
        self.db_path = db_path
        self.db = None

    async def connect(self):
        self.db = await aiosqlite.connect(self.db_path)

    async def init_db(self):
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                count INTEGER DEFAULT 0,
                max_value INTEGER DEFAULT 100,
                language TEXT DEFAULT 'en',
                active_chat_id INTEGER DEFAULT 1
            )
        """)
        await self.db.commit()

        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS chat_history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                chat_id INTEGER DEFAULT 1,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp DATETIME CURRENT_TIMESTAMP,
                active_chat_id INTEGER DEFAULT 1
            )
        """)
        await self.db.commit()

        try:
            await self.db.execute(
                "ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'en'"
            )
            await self.db.commit()
        except aiosqlite.OperationalError:
            pass

        try:
            await self.db.execute(
                "ALTER TABLE users ADD COLUMN active_chat_id INTEGER DEFAULT 1"
            )
            await self.db.commit()
        except aiosqlite.OperationalError:
            pass

    async def ensure_user(self, user_id: int) -> bool:
        async with self.db.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            exists = await cursor.fetchone()

        if not exists:
            await self.db.execute(
                "INSERT INTO users (user_id) VALUES (?)",
                (user_id,)
            )
            await self.db.commit()
            return True

        return False

    async def increment_count(self, user_id: int):
        await self.db.execute(
            "UPDATE users SET count = count + 1 WHERE user_id = ?",
            (user_id,)
        )
        await self.db.commit()

    async def set_language(self, user_id: int, language: str):
        await self.db.execute(
            "UPDATE users SET language = ? WHERE user_id = ?",
            (language, user_id)
        )
        await self.db.commit()

    async def set_max_value(self, user_id: int, max_value: int):
        await self.db.execute(
            "UPDATE users SET max_value = ? WHERE user_id = ?",
            (max_value, user_id)
        )
        await self.db.commit()

    async def set_active_chat(self, user_id: int, chat_id: int):
        await self.db.execute(
            "UPDATE users SET active_chat_id = ? WHERE user_id = ? AND chat_id = ?",
            (chat_id, user_id)
        )
        await self.db.commit()

    async def add_msg_db_ai(self, user_id: int, chat_id: int, role: str, content: str):
        await self.db.execute(
            "INSERT INTO chat_history (user_id, chat_id, role, content) VALUES (?, ?, ?, ?)",
            (user_id, chat_id, role, content)
        )
        await self.db.execute()
    
    async def get_language(self, user_id: int) -> str:
        async with self.db.execute(
            "SELECT language FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row and row[0]:
                return row[0]
            return "en"

    async def get_history(self, user_id: int, chat_id: int, limit: int = 10):
        async with self.db.execute(
            "SELECT role, content FROM chat_history WHERE user_id = ? AND chat_id = ? ORDER BY timestamp DESC LIMIT ?",
            (user_id, chat_id, limit)
        ) as cursor:
            rows = await cursor.fetchall()
            return [{"role": [0], "content": [1]} for row in reversed(rows)]

    async def clear_chat(self, user_id: int, chat_id: int):
        await self.db.execute(
            "DELETE FROM chat_history WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id)
        )
        await self.db.commit()

    async def get_user_chats(self, user_id):
        async with self.db.execute(
            "SELECT DISTINCT chat_id FROM chat_history WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return[row[0] for row in rows]

    async def get_active_chat(self, user_id: int) -> int:
        async with self.db.execute(
            "SELECT active_chat_id FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row and row[0]:
                return row[0]
                return 1

    async def get_users_stats(self, user_id: int) -> tuple[int, int]:
        async with self.db.execute(
            "SELECT count, max_value FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return row[0], row[1]
            else:
                return 0, 100

    async def close(self):
        if self.db:
            await self.db.close()