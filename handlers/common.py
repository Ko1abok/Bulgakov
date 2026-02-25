import logging
from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from keyboards.reply import main_menu, games_menu
from handlers.auth import USER_DATA, get_user_data  # Импортируем из auth

logger = logging.getLogger(__name__)

router = Router()

@router.message(F.text == "👤 Мой профиль")
async def my_profile(message: Message):
    """Отображение профиля пользователя"""
    try:
        user_id = message.from_user.id
        profile = USER_DATA.get(user_id)  # Используем USER_DATA из auth

        if not profile:
            await message.answer(
                "❌ Профиль не найден. Пройдите регистрацию (/start)",
                parse_mode="HTML"
            )
            return

        # Формируем информацию о профиле
        lines = [
            f"👤 <b>{profile.get('name', 'Не указано')} {profile.get('surname', '')}</b>",
            f"🆔 ID: <code>{user_id}</code>"
        ]

        if profile.get("username"):
            lines.append(f"📱 Username: @{profile['username']}")

        if profile.get("age"):
            lines.append(f"🎂 Возраст: {profile['age']} лет")

        if profile.get("gender"):
            gender_emoji = "👨" if profile['gender'] == "Мужской" else "👩" if profile['gender'] == "Женский" else "⚧️"
            lines.append(f"{gender_emoji} Пол: {profile['gender']}")

        if profile.get("region"):
            lines.append(f"📍 Регион: {profile['region']}")

        if profile.get("interests"):
            lines.append(f"❤️ Интересы: {profile['interests']}")

        if profile.get("phone"):
            lines.append(f"📞 Телефон: <code>{profile['phone']}</code>")

        text = "\n".join(lines)

        if profile.get("photo"):
            await message.answer_photo(
                photo=profile["photo"],
                caption=text,
                parse_mode="HTML"
            )
        else:
            await message.answer(text, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Error in my_profile: {e}")
        await message.answer("❌ Произошла ошибка", reply_markup=main_menu)
