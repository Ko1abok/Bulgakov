import asyncio
import logging
import sys
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage  # Используем MemoryStorage
from aiogram.types import BotCommand
from aiogram.filters import Command

from handlers import auth, common, knb, kub, book, navigation

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Токен не найден! Убедитесь, что BOT_TOKEN указан в .env")

async def set_commands(bot: Bot):
    """Установка команд бота"""
    commands = [
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="help", description="Помощь"),
        BotCommand(command="cancel", description="Отменить текущее действие"),
    ]
    await bot.set_my_commands(commands)

async def main() -> None:
    """Основная функция запуска бота"""

    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )

    # Используем MemoryStorage вместо Redis
    storage = MemoryStorage()
    logging.info("Using MemoryStorage (without Redis)")

    # Инициализация бота и диспетчера
    bot = Bot(token=TOKEN)
    dp = Dispatcher(storage=storage)

    # Подключаем роутеры
    dp.include_router(auth.router)
    dp.include_router(book.router)
    dp.include_router(knb.router)
    dp.include_router(kub.router)
    dp.include_router(common.router)
    dp.include_router(navigation.router)

    # Устанавливаем команды бота
    await set_commands(bot)

    # Удаляем вебхук
    await bot.delete_webhook(drop_pending_updates=True)

    # Информация о запуске
    bot_info = await bot.get_me()
    logging.info(f"Bot @{bot_info.username} started!")
    print(f"Bot @{bot_info.username} started! Press Ctrl+C to stop.")

    try:
        # Запускаем поллинг
        await dp.start_polling(bot)
    finally:
        # Закрываем сессию бота
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user.")
    except Exception as e:
        logging.error(f"Critical error: {e}", exc_info=True)
        sys.exit(1)