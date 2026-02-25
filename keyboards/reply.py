from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# Главное меню
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👤 Мой профиль"), KeyboardButton(text="🎮 Игры")],
        [KeyboardButton(text="📖 Книги"), KeyboardButton(text="ℹ️ О боте")],
        [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="🆘 Помощь")],
        [KeyboardButton(text="🔝 В начало")]
    ],
    resize_keyboard=True
)

# Меню игр
games_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✂️ Камень, ножницы, бумага")],
        [KeyboardButton(text="🎲 Угадай число на кубике")],
        [KeyboardButton(text="⬅️ Назад")]
    ],
    resize_keyboard=True
)

# Меню игры КНБ
rps_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🪨 Камень"), KeyboardButton(text="✂️ Ножницы")],
        [KeyboardButton(text="📄 Бумага")],
        [KeyboardButton(text="📊 Моя статистика"), KeyboardButton(text="📋 Правила игры")],
        [KeyboardButton(text="⬅️ Назад к играм"), KeyboardButton(text="⬅️ Назад")]
    ],
    resize_keyboard=True
)
dice_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="1️⃣"), KeyboardButton(text="2️⃣"), KeyboardButton(text="3️⃣")],
        [KeyboardButton(text="4️⃣"), KeyboardButton(text="5️⃣"), KeyboardButton(text="6️⃣")],
        [KeyboardButton(text="📊 Моя статистика"), KeyboardButton(text="📋 Правила игры")],
        [KeyboardButton(text="🎲 Бросить кубик")],
        [KeyboardButton(text="⬅️ Назад к играм"), KeyboardButton(text="⬅️ Назад")]
    ],
    resize_keyboard=True
)