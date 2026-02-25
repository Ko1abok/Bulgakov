import logging
import re
from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards.reply import main_menu

# Удалите или закомментируйте эту строку:
# from utils.redis_client import redis_client

logger = logging.getLogger(__name__)

router = Router()

class AuthStates(StatesGroup):
    waiting_for_phone = State()
    waiting_for_name = State()
    waiting_for_surname = State()
    waiting_for_gender = State()
    waiting_for_age = State()
    waiting_for_region = State()
    waiting_for_interests = State()
    waiting_for_photo = State()
    waiting_for_location = State()

# ВРЕМЕННОЕ ХРАНИЛИЩЕ В ПАМЯТИ
USER_DATA = {}

ADMIN_PHONES = {"+79821211540"}

REGIONS = ["Москва", "Санкт-Петербург", "Екатеринбург", "Ижевск", "Казань", "Воткинск", "Другой"]
INTERESTS = ["Спорт", "Музыка", "Кино", "Путешествия", "Игры", "Книги", "Робототехника"]

def normalize_phone(phone: str) -> str:
    """Нормализация номера телефона"""
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 11 and digits.startswith('8'):
        return '+7' + digits[1:]
    elif len(digits) == 11 and digits.startswith('7'):
        return '+' + digits
    elif len(digits) == 10:
        return '+7' + digits
    return '+' + digits

def is_valid_name(text: str) -> bool:
    """Проверка валидности имени/фамилии"""
    return bool(re.fullmatch(r"[а-яА-ЯёЁa-zA-Z\- ]+", text.strip()))

@router.message(CommandStart())
@router.message(Command("start"))
@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    try:
        await state.clear()
        user_id = message.from_user.id
        logger.info(f"User {user_id} started bot with /start")

        # Проверяем, зарегистрирован ли пользователь
        if user_id in USER_DATA:
            await message.answer(
                f"👋 С возвращением, {USER_DATA[user_id].get('name', 'пользователь')}!",
                reply_markup=main_menu
            )
            return

        await message.answer(
            "👋 Добро пожаловать в бот!\n\n"
            "Для начала работы необходимо зарегистрироваться.\n"
            "Нажмите кнопку ниже, чтобы начать:",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="🚀 Запустить регистрацию")]],
                resize_keyboard=True
            )
        )
    except Exception as e:
        logger.error(f"Error in cmd_start: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")

@router.message(F.text == "🚀 Запустить регистрацию")
async def request_phone(message: Message, state: FSMContext):
    """Запрос номера телефона"""
    await message.answer(
        "📱 Для регистрации необходимо предоставить номер телефона.\n"
        "Нажмите кнопку ниже:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="📞 Отправить номер", request_contact=True)]],
            resize_keyboard=True
        )
    )
    await state.set_state(AuthStates.waiting_for_phone)

# --- Получение номера ---
@router.message(AuthStates.waiting_for_phone, F.contact)
async def handle_phone(message: Message, state: FSMContext):
    """Обработка полученного контакта"""
    try:
        phone = message.contact.phone_number
        phone = normalize_phone(phone)

        user_id = message.from_user.id
        await state.update_data(phone=phone, user_id=user_id)

        # Проверка на администратора
        if phone in ADMIN_PHONES:
            await message.answer(
                "✅ Вы вошли как администратор.",
                reply_markup=main_menu
            )
            await state.clear()
            return

        # Проверка существующего пользователя
        if user_id in USER_DATA:
            await message.answer(
                "✅ Добро пожаловать!",
                reply_markup=main_menu
            )
            await state.clear()
            return

        await message.answer(
            "📝 Введите ваше имя:",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text="Отмена")]],
                resize_keyboard=True
            )
        )
        await state.set_state(AuthStates.waiting_for_name)

    except Exception as e:
        logger.error(f"Error in handle_phone: {e}")
        await message.answer("❌ Произошла ошибка. Попробуйте еще раз.")
        await state.clear()

# --- РЕГИСТРАЦИЯ ---
@router.message(AuthStates.waiting_for_name)
async def handle_name(message: Message, state: FSMContext):
    """Обработка имени"""
    if message.text == "Отмена":
        await cmd_start(message, state)
        return

    if not is_valid_name(message.text):
        await message.answer("❌ Не похоже на имя. Попробуйте еще раз")
        return

    await state.update_data(name=message.text.strip().title())
    await message.answer("📝 Введите вашу фамилию:")
    await state.set_state(AuthStates.waiting_for_surname)

@router.message(AuthStates.waiting_for_surname)
async def handle_surname(message: Message, state: FSMContext):
    """Обработка фамилии"""
    if message.text == "Отмена":
        await cmd_start(message, state)
        return

    if not is_valid_name(message.text):
        await message.answer("❌ Не похоже на фамилию. Попробуйте еще раз")
        return

    await state.update_data(surname=message.text.strip().title())

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👨 Мужской"), KeyboardButton(text="👩 Женский")],
            [KeyboardButton(text="⚪️ Пропустить")]
        ],
        resize_keyboard=True
    )
    await message.answer("👤 Укажите пол:", reply_markup=kb)
    await state.set_state(AuthStates.waiting_for_gender)

@router.message(AuthStates.waiting_for_gender)
async def handle_gender(message: Message, state: FSMContext):
    """Обработка пола"""
    if message.text in ("👨 Мужской", "👩 Женский"):
        gender = message.text.replace("👨 ", "").replace("👩 ", "")
        await state.update_data(gender=gender)
    elif message.text == "⚪️ Пропустить":
        await state.update_data(gender=None)
    else:
        await message.answer("❌ Пожалуйста, используйте кнопки.")
        return

    await message.answer("📅 Укажите ваш возраст (например, 25):")
    await state.set_state(AuthStates.waiting_for_age)

@router.message(AuthStates.waiting_for_age)
async def handle_age(message: Message, state: FSMContext):
    """Обработка возраста"""
    if message.text == "Отмена":
        await cmd_start(message, state)
        return

    if not message.text.isdigit() or not (14 <= int(message.text) <= 100):
        await message.answer("❌ Возраст должен быть от 14 до 100 лет. Попробуйте еще раз.")
        return

    await state.update_data(age=int(message.text))

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=r)] for r in REGIONS],
        resize_keyboard=True
    )
    await message.answer("🏠 Выберите ваш регион:", reply_markup=kb)
    await state.set_state(AuthStates.waiting_for_region)

@router.message(AuthStates.waiting_for_region)
async def handle_region(message: Message, state: FSMContext):
    """Обработка региона"""
    if message.text not in REGIONS:
        await message.answer("❌ Пожалуйста, выберите регион из списка.")
        return

    await state.update_data(region=message.text)

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=i)] for i in INTERESTS] +
                [[KeyboardButton(text="⚪️ Пропустить")]],
        resize_keyboard=True
    )
    await message.answer("🎯 Выберите ваш интерес:", reply_markup=kb)
    await state.set_state(AuthStates.waiting_for_interests)

@router.message(AuthStates.waiting_for_interests)
async def handle_interests(message: Message, state: FSMContext):
    """Обработка интересов"""
    if message.text in INTERESTS:
        await state.update_data(interests=message.text)
    elif message.text == "⚪️ Пропустить":
        await state.update_data(interests=None)
    else:
        await message.answer("❌ Пожалуйста, выберите из списка.")
        return

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⚪️ Пропустить")]],
        resize_keyboard=True
    )
    await message.answer("📸 Загрузите фото или нажмите «Пропустить»:", reply_markup=kb)
    await state.set_state(AuthStates.waiting_for_photo)

@router.message(AuthStates.waiting_for_photo, F.photo)
async def handle_photo(message: Message, state: FSMContext):
    """Обработка фото"""
    try:
        photo = message.photo[-1].file_id
        await state.update_data(photo=photo)
        await ask_location(message, state)
    except Exception as e:
        logger.error(f"Error in handle_photo: {e}")
        await message.answer("❌ Не удалось сохранить фото. Попробуйте еще раз.")

@router.message(AuthStates.waiting_for_photo, F.text == "⚪️ Пропустить")
async def skip_photo(message: Message, state: FSMContext):
    """Пропуск загрузки фото"""
    await state.update_data(photo=None)
    await ask_location(message, state)

@router.message(AuthStates.waiting_for_photo)
async def invalid_photo(message: Message):
    """Обработка некорректного ввода фото"""
    await message.answer("❌ Пожалуйста, отправьте фото или нажмите «Пропустить».")

async def ask_location(message: Message, state: FSMContext):
    """Запрос геопозиции"""
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Отправить геопозицию", request_location=True)],
            [KeyboardButton(text="⚪️ Пропустить")]
        ],
        resize_keyboard=True
    )
    await message.answer("🗺 Отправьте геопозицию или пропустите:", reply_markup=kb)
    await state.set_state(AuthStates.waiting_for_location)

@router.message(AuthStates.waiting_for_location, F.location)
async def handle_location(message: Message, state: FSMContext):
    """Обработка геопозиции"""
    try:
        location = f"{message.location.latitude},{message.location.longitude}"
        await complete_registration(message, state, location)
    except Exception as e:
        logger.error(f"Error in handle_location: {e}")
        await message.answer("❌ Не удалось сохранить геопозицию. Попробуйте еще раз.")

@router.message(AuthStates.waiting_for_location, F.text == "⚪️ Пропустить")
async def skip_location(message: Message, state: FSMContext):
    """Пропуск геопозиции"""
    await complete_registration(message, state, None)

@router.message(AuthStates.waiting_for_location)
async def invalid_location(message: Message):
    """Обработка некорректного ввода локации"""
    await message.answer("❌ Пожалуйста, отправьте геопозицию или нажмите «Пропустить».")

async def complete_registration(message: Message, state: FSMContext, location: str | None):
    """Завершение регистрации"""
    try:
        data = await state.get_data()
        user_id = data["user_id"]

        # Сохраняем данные в временное хранилище
        USER_DATA[user_id] = {
            "user_id": user_id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "name": data.get("name"),
            "surname": data.get("surname"),
            "gender": data.get("gender"),
            "age": data.get("age"),
            "region": data.get("region"),
            "interests": data.get("interests"),
            "photo": data.get("photo"),
            "phone": data.get("phone"),
            "location": location,
            "registered_at": message.date.isoformat() if message.date else None
        }

        logger.info(f"User {user_id} registered successfully")

        await message.answer(
            "✅ Регистрация успешно завершена!",
            reply_markup=main_menu
        )
        await state.clear()

    except Exception as e:
        logger.error(f"Error in complete_registration: {e}")
        await message.answer("❌ Произошла ошибка при сохранении данных.")
        await state.clear()

# Вспомогательные функции
def get_user_data(user_id: int) -> dict | None:
    """Получение данных пользователя"""
    return USER_DATA.get(user_id)

def user_exists(user_id: int) -> bool:
    """Проверка существования пользователя"""
    return user_id in USER_DATA