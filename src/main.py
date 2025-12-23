"""Main entry point for the Price Alert Bot."""

import asyncio
import logging
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .config import get_settings
from .database.repository import init_db
from .bot.handlers import router
from .services.alert_monitor import AlertMonitor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


async def main() -> None:
    """Main async entry point."""
    settings = get_settings()
    
    # Set log level
    logging.getLogger().setLevel(settings.log_level)
    
    logger.info("🚀 Starting Price Alert Bot...")
    
    # Initialize database
    await init_db()
    logger.info("✅ Database initialized")
    
    # Create bot instance
    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Create dispatcher
    dp = Dispatcher()
    dp.include_router(router)
    
    # Create scheduler
    scheduler = AsyncIOScheduler()
    
    # Create and start alert monitor
    alert_monitor = AlertMonitor(bot)
    await alert_monitor.start(scheduler)
    scheduler.start()
    logger.info("✅ Alert monitor started")
    
    try:
        # Start polling
        logger.info("✅ Bot is running. Press Ctrl+C to stop.")
        await dp.start_polling(bot)
    finally:
        # Cleanup
        logger.info("Shutting down...")
        await alert_monitor.stop()
        scheduler.shutdown(wait=False)
        await bot.session.close()
        logger.info("👋 Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
