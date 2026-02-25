import random
import logging
from typing import Dict
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.markdown import hbold
from keyboards.reply import rps_menu, games_menu, main_menu

logger = logging.getLogger(__name__)

router = Router()

class RPSStates(StatesGroup):
    playing = State()

player_stats: Dict[int, Dict[str, int]] = {}

CHOICES = {
    "🪨 Камень": "🪨",
    "✂️ Ножницы": "✂️",
    "📄 Бумага": "📄"
}

WINNING_COMBINATIONS = {
    "🪨": "✂️",
    "✂️": "📄",
    "📄": "🪨"
}

CHOICE_NAMES = {
    "🪨": "камень",
    "✂️": "ножницы",
    "📄": "бумагу"
}

WIN_MESSAGES = ["🎉 Победа!", "🌟 Вы победили!", "🏆 Отличный ход!"]
LOSE_MESSAGES = ["😢 Вы проиграли", "💪 Попробуйте еще!", "🎯 В следующий раз повезет!"]
DRAW_MESSAGES = ["🤝 Ничья!", "🔄 Ничья!", "⚖️ Равная борьба!"]

def get_random_message(messages: list) -> str:
    return random.choice(messages)

def update_stats(user_id: int, result: str) -> None:
    if user_id not in player_stats:
        player_stats[user_id] = {"wins": 0, "losses": 0, "draws": 0, "total": 0}

    stats = player_stats[user_id]
    stats["total"] += 1

    if result == "win":
        stats["wins"] += 1
    elif result == "lose":
        stats["losses"] += 1
    elif result == "draw":
        stats["draws"] += 1

def get_stats_text(user_id: int) -> str:
    if user_id not in player_stats:
        return "📊 Статистика пока пуста"

    stats = player_stats[user_id]
    win_rate = (stats["wins"] / stats["total"] * 100) if stats["total"] > 0 else 0

    return (
        f"📊 Статистика:\n"
        f"🎮 Игр: {stats['total']}\n"
        f"🏆 Побед: {stats['wins']}\n"
        f"💔 Поражений: {stats['losses']}\n"
        f"🤝 Ничьих: {stats['draws']}\n"
        f"📈 Win rate: {win_rate:.1f}%"
    )

@router.message(F.text == "✂️ Камень, ножницы, бумага")
async def start_rps(message: Message, state: FSMContext):
    await state.set_state(RPSStates.playing)
    await message.answer(
        "🎮 Камень, ножницы, бумага\n\nВыберите свой ход:",
        reply_markup=rps_menu
    )

@router.message(RPSStates.playing, F.text.in_(CHOICES.keys()))
async def play_rps(message: Message, state: FSMContext):
    user_choice_emoji = CHOICES[message.text]
    bot_choice_emoji = random.choice(list(CHOICES.values()))

    if user_choice_emoji == bot_choice_emoji:
        result = "draw"
        result_message = get_random_message(DRAW_MESSAGES)
    elif WINNING_COMBINATIONS[user_choice_emoji] == bot_choice_emoji:
        result = "win"
        result_message = get_random_message(WIN_MESSAGES)
    else:
        result = "lose"
        result_message = get_random_message(LOSE_MESSAGES)

    update_stats(message.from_user.id, result)
    stats_text = get_stats_text(message.from_user.id)

    await message.answer(
        f"{hbold('Ваш выбор:')} {user_choice_emoji}\n"
        f"{hbold('Выбор бота:')} {bot_choice_emoji}\n\n"
        f"{result_message}\n\n"
        f"{stats_text}",
        reply_markup=rps_menu,
        parse_mode="HTML"
    )

@router.message(RPSStates.playing, F.text == "📊 Моя статистика")
async def show_rps_stats(message: Message, state: FSMContext):
    stats_text = get_stats_text(message.from_user.id)
    await message.answer(stats_text, reply_markup=rps_menu)

@router.message(RPSStates.playing, F.text == "📋 Правила игры")
async def show_rps_rules(message: Message, state: FSMContext):
    rules = (
        "📋 Правила:\n\n"
        "• Камень 🪨 побеждает ножницы ✂️\n"
        "• Ножницы ✂️ побеждают бумагу 📄\n"
        "• Бумага 📄 побеждает камень 🪨\n\n"
        "Если выборы совпадают - ничья!"
    )
    await message.answer(rules, reply_markup=rps_menu)

@router.message(F.text == "⬅️ Назад к играм")
async def back_to_games_rps(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Выберите игру:", reply_markup=games_menu)

@router.message(F.text == "⬅️ Назад")
async def back_to_main_rps(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu)

# УДАЛЯЕМ этот обработчик или делаем его специфичным
# @router.callback_query()
# async def handle_rps_callback(callback: CallbackQuery):
#     await callback.answer("Используйте кнопки для игры!", show_alert=True)