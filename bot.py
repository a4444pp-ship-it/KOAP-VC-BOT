import asyncio
import logging
from aiogram import Bot, Dispatcher
from app.config import settings
from app.handlers import router
from app.database import init_db

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("koap")

async def main():
    if not settings.bot_token or not settings.owner_id:
        raise RuntimeError("Set BOT_TOKEN and OWNER_ID in hosting environment.")
    await init_db()
    bot = Bot(settings.bot_token)
    dp = Dispatcher()
    dp.include_router(router)
    log.info("KOAP VC Manager started")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
