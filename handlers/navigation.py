import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.utils.markdown import hbold, hitalic
from keyboards.reply import main_menu, games_menu, rps_menu, dice_menu

# Настройка логирования
logger = logging.getLogger(__name__)

router = Router()

# Константы с описаниями
ABOUT_TEXT = """
🤖 <b>Многофункциональный бот</b>

Этот бот создан для развлечения и чтения книг.

<b>🎮 Доступные игры:</b>
• ✂️ Камень, ножницы, бумага
• 🎲 Угадай число на кубике

<b>📚 Читалка книг:</b>
• Более 30 произведений мировой литературы
• Удобная навигация по частям
• Закладки для продолжения чтения

<b>👤 Профиль пользователя:</b>
• Регистрация с номером телефона
• Заполнение анкеты (имя, возраст, интересы)
• Возможность добавить фото и геопозицию

<b>⚙️ Как пользоваться:</b>
1. Нажмите /start для регистрации
2. Заполните анкету
3. Выбирайте игры или чтение в меню

<b>📊 Доступные разделы:</b>
• 👤 Мой профиль - просмотр анкеты
• 🎮 Игры - выбор игры
• 📖 Книги - чтение литературы
• ℹ️ О боте - информация
• 📊 Статистика - данные бота
• 🆘 Помощь - подсказки

Приятного использования! 🌟
"""

GAMES_TEXT = """
🎮 <b>Выберите игру:</b>

<b>✂️ Камень, ножницы, бумага</b>
Классическая игра на удачу:
• Камень 🪨 побеждает ножницы ✂️
• Ножницы ✂️ побеждают бумагу 📄
• Бумага 📄 побеждает камень 🪨

<b>🎲 Угадай число на кубике</b>
Попробуй угадать число:
• Выбери число от 1 до 6
• Бот бросает кубик
• Если угадал — победа!

<i>В каждой игре ведется статистика и отслеживаются серии побед!</i>
"""

@router.message(F.text == "🎮 Игры")
async def show_games(message: Message, state: FSMContext):
    """Показ меню игр"""
    try:
        # Очищаем состояние, если было
        await state.clear()

        logger.info(f"User {message.from_user.id} opened games menu")

        await message.answer(
            GAMES_TEXT,
            reply_markup=games_menu,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in show_games: {e}")
        await message.answer(
            "❌ Произошла ошибка. Пожалуйста, попробуйте позже.",
            reply_markup=main_menu
        )

@router.message(F.text == "ℹ️ О боте")
async def about_bot(message: Message, state: FSMContext):
    """Информация о боте"""
    try:
        # Очищаем состояние, если было
        await state.clear()

        logger.info(f"User {message.from_user.id} requested about info")

        await message.answer(
            ABOUT_TEXT,
            reply_markup=main_menu,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
    except Exception as e:
        logger.error(f"Error in about_bot: {e}")
        await message.answer(
            "ℹ️ Бот создан для игр и чтения книг. Используйте меню для навигации.",
            reply_markup=main_menu
        )

@router.message(F.text == "⬅️ Назад")
async def back_to_main(message: Message, state: FSMContext):
    """Возврат в главное меню"""
    try:
        # Получаем текущее состояние до очистки для логирования
        current_state = await state.get_state()

        # Очищаем все состояния
        await state.clear()

        logger.info(f"User {message.from_user.id} returned to main menu. Previous state: {current_state}")

        await message.answer(
            "🏠 <b>Главное меню</b>\n\n"
            "Выберите раздел:",
            reply_markup=main_menu,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in back_to_main: {e}")
        await message.answer(
            "🏠 Главное меню:",
            reply_markup=main_menu
        )

@router.message(F.text == "⬅️ Назад к играм")
async def back_to_games(message: Message, state: FSMContext):
    """Возврат в меню игр"""
    try:
        # Получаем текущее состояние
        current_state = await state.get_state()

        # Очищаем состояние игры
        await state.clear()

        logger.info(f"User {message.from_user.id} returned to games menu. Previous state: {current_state}")

        await message.answer(
            "🎮 <b>Меню игр</b>\n\n"
            "Выберите игру:",
            reply_markup=games_menu,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in back_to_games: {e}")
        await message.answer(
            "🎮 Выберите игру:",
            reply_markup=games_menu
        )

@router.message(F.text == "🏠 Главное меню")
async def main_menu_shortcut(message: Message, state: FSMContext):
    """Быстрый возврат в главное меню"""
    try:
        await state.clear()

        await message.answer(
            "🏠 <b>Главное меню</b>",
            reply_markup=main_menu,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in main_menu_shortcut: {e}")
        await message.answer(
            "🏠 Главное меню:",
            reply_markup=main_menu
        )

@router.message(F.text == "🔝 В начало")
async def go_to_start(message: Message, state: FSMContext):
    """Переход к началу (аналог /start)"""
    try:
        await state.clear()

        welcome_text = (
            f"{hbold('👋 Добро пожаловать!')}\n\n"
            f"Я бот с играми и читалкой книг.\n\n"
            f"• Для просмотра профиля нажмите {hbold('👤 Мой профиль')}\n"
            f"• Для игр выберите {hbold('🎮 Игры')}\n"
            f"• Для чтения нажмите {hbold('📖 Книги')}\n\n"
            f"Если вы еще не зарегистрированы, нажмите /start"
        )

        await message.answer(
            welcome_text,
            reply_markup=main_menu,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Error in go_to_start: {e}")
        await message.answer(
            "👋 Добро пожаловать! Используйте меню для навигации.",
            reply_markup=main_menu
        )

@router.message(F.text == "📊 Статистика")
async def show_stats_shortcut(message: Message, state: FSMContext):
    """Быстрый показ статистики (перенаправляет в common.py)"""
    try:
        # Просто передаем обработку в другой хендлер через эхо
        # Этот метод будет перехвачен хендлером в common.py
        await state.clear()

        # Импортируем функцию из common.py для избежания циклических импортов
        from handlers.common import show_stats

        # Вызываем функцию напрямую
        await show_stats(message)

    except ImportError:
        logger.error("Could not import show_stats from common")
        await message.answer(
            "📊 Статистика временно недоступна",
            reply_markup=main_menu
        )
    except Exception as e:
        logger.error(f"Error in show_stats_shortcut: {e}")
        await message.answer(
            "📊 Статистика временно недоступна",
            reply_markup=main_menu
        )

@router.message(F.text == "🆘 Помощь")
async def show_help_shortcut(message: Message, state: FSMContext):
    """Быстрый показ помощи (перенаправляет в common.py)"""
    try:
        await state.clear()

        from handlers.common import show_help
        await show_help(message)

    except ImportError:
        logger.error("Could not import show_help from common")
        help_text = (
            "🆘 <b>Помощь</b>\n\n"
            "• /start - начать работу/регистрация\n"
            "• /cancel - отменить действие\n\n"
            "Используйте кнопки меню для навигации!"
        )
        await message.answer(help_text, reply_markup=main_menu, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error in show_help_shortcut: {e}")
        await message.answer(
            "🆘 Используйте кнопки меню для навигации",
            reply_markup=main_menu
        )

@router.message()
async def handle_unknown_navigation(message: Message, state: FSMContext):
    """Обработка неизвестных команд в навигации"""
    # Проверяем, есть ли активное состояние
    current_state = await state.get_state()

    if current_state:
        # Если есть состояние, значит пользователь в каком-то процессе
        # Не отвечаем, чтобы не мешать другим хендлерам
        return

    # Если нет состояния, предлагаем вернуться в меню
    await message.answer(
        "🤔 Я не понимаю эту команду.\n"
        "Пожалуйста, используйте кнопки меню.",
        reply_markup=main_menu
    )