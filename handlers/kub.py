import logging
import random
from typing import Dict, Tuple
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.markdown import hbold, hitalic, hcode
from keyboards.reply import dice_menu, games_menu, main_menu

# Настройка логирования
logger = logging.getLogger(__name__)

router = Router()

# Класс для состояний игры
class DiceStates(StatesGroup):
    playing = State()

# Словарь для хранения статистики игроков
player_stats: Dict[int, Dict[str, int]] = {}

# Константы игры
EMOJI_TO_NUM = {
    "1️⃣": 1, "2️⃣": 2, "3️⃣": 3,
    "4️⃣": 4, "5️⃣": 5, "6️⃣": 6
}

NUM_TO_EMOJI = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣"]

# Сообщения для разных результатов
WIN_MESSAGES = [
    "🎯 Поздравляю! Вы угадали!",
    "🌟 Блестяще! Точное попадание!",
    "🎲 Удача на вашей стороне!",
    "⭐ Невероятно! Вы выиграли!",
    "🏆 Мастер угадывания!",
    "✨ Прямо в яблочко!"
]

LOSE_MESSAGES = [
    "😢 В следующий раз повезет!",
    "💪 Попробуйте еще раз!",
    "🎯 Почти угадали!",
    "📈 Анализируйте и пробуйте снова!",
    "🍀 Удача отвернулась, но не сдавайтесь!",
    "🔄 Реванш?"
]

def get_random_win_message() -> str:
    """Получение случайного сообщения о победе"""
    return random.choice(WIN_MESSAGES)

def get_random_lose_message() -> str:
    """Получение случайного сообщения о поражении"""
    return random.choice(LOSE_MESSAGES)

def update_stats(user_id: int, won: bool) -> None:
    """Обновление статистики игрока"""
    if user_id not in player_stats:
        player_stats[user_id] = {
            "wins": 0,
            "losses": 0,
            "total": 0,
            "streak": 0,
            "max_streak": 0,
            "last_game": None
        }

    stats = player_stats[user_id]
    stats["total"] += 1
    stats["last_game"] = datetime.now().isoformat()

    if won:
        stats["wins"] += 1
        stats["streak"] += 1
        if stats["streak"] > stats["max_streak"]:
            stats["max_streak"] = stats["streak"]
    else:
        stats["losses"] += 1
        stats["streak"] = 0

def get_stats_text(user_id: int) -> str:
    """Получение текста статистики"""
    if user_id not in player_stats:
        return "📊 Статистика пока пуста"

    stats = player_stats[user_id]
    win_rate = (stats["wins"] / stats["total"] * 100) if stats["total"] > 0 else 0

    # Определяем смайлик для streak
    streak_emoji = "🔥" if stats["streak"] > 2 else "📈" if stats["streak"] > 0 else "📊"

    return (
        f"{hbold('📊 Статистика в "Угадай число"')}\n\n"
        f"🎮 Всего игр: {stats['total']}\n"
        f"🏆 Побед: {stats['wins']}\n"
        f"💔 Поражений: {stats['losses']}\n"
        f"📈 Процент побед: {win_rate:.1f}%\n"
        f"{streak_emoji} Текущая серия: {stats['streak']}\n"
        f"⭐ Лучшая серия: {stats['max_streak']}"
    )

@router.message(F.text == "🎲 Угадай число на кубике")
async def start_dice(message: Message, state: FSMContext):
    """Начало игры в угадай число"""
    try:
        user_id = message.from_user.id
        logger.info(f"Start dice game by user {user_id}")

        # Устанавливаем состояние игры
        await state.set_state(DiceStates.playing)

        # Формируем приветственное сообщение
        welcome_text = (
            f"{hbold('🎲 Угадай число на кубике')}\n\n"
            f"{hitalic('Правила игры:')}\n"
            f"• Выберите число от 1 до 6\n"
            f"• Бот бросает кубик\n"
            f"• Если числа совпадают - вы выиграли! 🎯\n\n"
            f"{hbold('Выберите число:')}"
        )

        await message.answer(
            welcome_text,
            reply_markup=dice_menu,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка при запуске игры: {e}")
        await message.answer(
            "❌ Произошла ошибка при запуске игры",
            reply_markup=games_menu
        )

@router.message(DiceStates.playing, F.text.in_(EMOJI_TO_NUM.keys()))
async def play_dice(message: Message, state: FSMContext):
    """Обработка выбора числа"""
    try:
        user_id = message.from_user.id
        logger.info(f"Получен выбор: '{message.text}' от пользователя {user_id}")

        # Получаем выбор пользователя
        user_guess = EMOJI_TO_NUM[message.text]

        # Генерируем результат броска кубика
        real_roll = random.randint(1, 6)

        logger.info(f"User guess: {user_guess}, Real roll: {real_roll}")

        # Определяем результат
        won = user_guess == real_roll
        result_emoji = "🎯" if won else "❌"

        # Обновляем статистику
        update_stats(user_id, won)

        # Получаем статистику
        stats_text = get_stats_text(user_id)

        # Выбираем сообщение в зависимости от результата
        result_message = get_random_win_message() if won else get_random_lose_message()

        # Получаем эмодзи для выпавшего числа
        dice_emoji = NUM_TO_EMOJI[real_roll - 1]

        # Добавляем анимацию для кубика (эмодзи кубика)
        dice_animation = "🎲" * 3 + " " + dice_emoji

        # Формируем сообщение о результате
        game_result_text = (
            f"{hbold('🎲 Угадай число')}\n\n"
            f"{hbold('Ваш выбор:')} {message.text}\n"
            f"{hbold('Кубик:')} {dice_animation}\n\n"
            f"{result_emoji} {hbold(result_message)}\n\n"
            f"{stats_text}"
        )

        await message.answer(
            game_result_text,
            reply_markup=dice_menu,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка при игре: {e}")
        await message.answer(
            "❌ Произошла ошибка во время игры",
            reply_markup=dice_menu
        )

@router.message(DiceStates.playing, F.text == "📊 Моя статистика")
async def show_dice_stats(message: Message, state: FSMContext):
    """Показ статистики игрока"""
    try:
        stats_text = get_stats_text(message.from_user.id)

        await message.answer(
            stats_text,
            reply_markup=dice_menu,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка при показе статистики: {e}")
        await message.answer(
            "❌ Не удалось загрузить статистику",
            reply_markup=dice_menu
        )

@router.message(DiceStates.playing, F.text == "📋 Правила игры")
async def show_dice_rules(message: Message, state: FSMContext):
    """Показ правил игры"""
    try:
        rules_text = (
            f"{hbold('📋 Правила игры "Угадай число на кубике"')}\n\n"
            f"{hbold('Как играть:')}\n"
            f"1️⃣ Выберите число от 1 до 6\n"
            f"2️⃣ Бот бросает кубик\n"
            f"3️⃣ Если ваше число совпадает с выпавшим - вы победили!\n\n"
            f"{hbold('Особенности:')}\n"
            f"• Игра полностью основана на удаче 🍀\n"
            f"• Шанс угадать - 1 к 6 (около 16.7%)\n"
            f"• Ведется статистика всех игр\n"
            f"• Можно отслеживать серии побед\n\n"
            f"{hbold('Советы:')}\n"
            f"• Играйте несколько раз для накопления статистики\n"
            f"• Следите за своими сериями побед\n"
            f"• Помните - это просто игра для развлечения! 🎮"
        )

        await message.answer(
            rules_text,
            reply_markup=dice_menu,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка при показе правил: {e}")
        await message.answer(
            "❌ Не удалось загрузить правила",
            reply_markup=dice_menu
        )

@router.message(DiceStates.playing, F.text == "🎲 Бросить кубик")
async def roll_dice_animation(message: Message, state: FSMContext):
    """Анимация броска кубика (без угадывания)"""
    try:
        real_roll = random.randint(1, 6)
        dice_emoji = NUM_TO_EMOJI[real_roll - 1]

        # Создаем эффект броска
        animation = [
            "🎲 * бросает кубик *",
            "🎲🎲 * крутится *",
            "🎲🎲🎲 * еще немного *",
            f"🎲 Выпало: {dice_emoji}"
        ]

        await message.answer(
            f"{hbold('🎲 Бросок кубика')}\n\n" + "\n".join(animation),
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка при броске кубика: {e}")
        await message.answer(
            "❌ Произошла ошибка",
            reply_markup=dice_menu
        )

@router.message(F.text == "⬅️ Назад к играм")
async def back_to_games(message: Message, state: FSMContext):
    """Возврат в меню игр"""
    try:
        # Очищаем состояние игры
        await state.clear()

        await message.answer(
            "🎮 Выберите игру:",
            reply_markup=games_menu
        )

    except Exception as e:
        logger.error(f"Ошибка при возврате к играм: {e}")
        await message.answer(
            "❌ Произошла ошибка",
            reply_markup=main_menu
        )

@router.message(F.text == "⬅️ Назад")
async def back_to_main(message: Message, state: FSMContext):
    """Возврат в главное меню"""
    try:
        # Очищаем состояние игры
        await state.clear()

        await message.answer(
            "🏠 Главное меню:",
            reply_markup=main_menu
        )

    except Exception as e:
        logger.error(f"Ошибка при возврате в главное меню: {e}")
        await message.answer(
            "❌ Произошла ошибка",
            reply_markup=main_menu
        )

@router.message(DiceStates.playing)
async def handle_invalid_input(message: Message, state: FSMContext):
    """Обработка некорректного ввода во время игры"""
    try:
        await message.answer(
            "❌ Пожалуйста, выберите число от 1 до 6 с помощью кнопок!\n"
            "Или нажмите «⬅️ Назад к играм» для выхода.",
            reply_markup=dice_menu
        )

    except Exception as e:
        logger.error(f"Ошибка при обработке некорректного ввода: {e}")
        await message.answer(
            "❌ Произошла ошибка",
            reply_markup=main_menu
        )

@router.callback_query(F.data.startswith("dice_"))  # Только для кубика
async def handle_dice_callback(callback: CallbackQuery):
    await callback.answer("Используйте кнопки для игры!", show_alert=True)