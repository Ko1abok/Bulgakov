import logging
import random
import asyncio
from typing import List, Dict, Optional
from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramBadRequest
import aiohttp
from bs4 import BeautifulSoup

from keyboards.reply import main_menu

# Настройка логирования
logger = logging.getLogger(__name__)

router = Router()

# Типы для состояний чтения
class ReadingState:
    def __init__(self, article_index: int = 0, part_index: int = 0):
        self.article_index = article_index
        self.part_index = part_index
        self.bookmark_article: Optional[int] = None
        self.bookmark_part: Optional[int] = None

# Хранилище состояний пользователей
user_reading_states: Dict[int, ReadingState] = {}

def escape_markdown(text: str) -> str:
    """Экранирование специальных символов для MarkdownV2"""
    special_chars = r'_*[]()~`>#+-=|{}.!'
    for char in special_chars:
        text = text.replace(char, '\\' + char)
    return text

# Расширенный список книг
ARTICLES = [
    # Русская классика
    {"title": "Война и мир - Лев Толстой", "url": "https://ru.wikipedia.org/wiki/Война_и_мир"},
    {"title": "Преступление и наказание - Фёдор Достоевский", "url": "https://ru.wikipedia.org/wiki/Преступление_и_наказание"},
    {"title": "Мастер и Маргарита - Михаил Булгаков", "url": "https://ru.wikipedia.org/wiki/Мастер_и_Маргарита"},
    {"title": "Евгений Онегин - Александр Пушкин", "url": "https://ru.wikipedia.org/wiki/Евгений_Онегин"},
    {"title": "Мцыри - Михаил Лермонтов", "url": "https://ru.wikipedia.org/wiki/Мцыри"},
    {"title": "Горе от ума - Александр Грибоедов", "url": "https://ru.wikipedia.org/wiki/Горе_от_ума"},
    {"title": "Тихий Дон - Михаил Шолохов", "url": "https://ru.wikipedia.org/wiki/Тихий_Дон"},
    {"title": "Анна Каренина - Лев Толстой", "url": "https://ru.wikipedia.org/wiki/Анна_Каренина"},
    {"title": "Идиот - Фёдор Достоевский", "url": "https://ru.wikipedia.org/wiki/Идиот_(роман)"},
    {"title": "Отцы и дети - Иван Тургенев", "url": "https://ru.wikipedia.org/wiki/Отцы_и_дети"},

    # Зарубежная классика
    {"title": "Гарри Поттер и философский камень - Дж. Роулинг", "url": "https://ru.wikipedia.org/wiki/Гарри_Поттер_и_философский_камень"},
    {"title": "Властелин колец - Дж. Толкин", "url": "https://ru.wikipedia.org/wiki/Властелин_колец"},
    {"title": "Три мушкетера - Александр Дюма", "url": "https://ru.wikipedia.org/wiki/Три_мушкетёра"},
    {"title": "Граф Монте-Кристо - Александр Дюма", "url": "https://ru.wikipedia.org/wiki/Граф_Монте-Кристо"},
    {"title": "Собор Парижской Богоматери - Виктор Гюго", "url": "https://ru.wikipedia.org/wiki/Собор_Парижской_Богоматери"},
    {"title": "Отверженные - Виктор Гюго", "url": "https://ru.wikipedia.org/wiki/Отверженные"},
    {"title": "Дон Кихот - Мигель Сервантес", "url": "https://ru.wikipedia.org/wiki/Дон_Кихот"},
    {"title": "Ромео и Джульетта - Уильям Шекспир", "url": "https://ru.wikipedia.org/wiki/Ромео_и_Джульетта"},
    {"title": "Гамлет - Уильям Шекспир", "url": "https://ru.wikipedia.org/wiki/Гамлет"},
    {"title": "Декамерон - Джованни Боккаччо", "url": "https://ru.wikipedia.org/wiki/Декамерон"},

    # Современная литература
    {"title": "Метро 2033 - Дмитрий Глуховский", "url": "https://ru.wikipedia.org/wiki/Метро_2033"},
    {"title": "Пикник на обочине - Стругацкие", "url": "https://ru.wikipedia.org/wiki/Пикник_на_обочине"},
    {"title": "1984 - Джордж Оруэлл", "url": "https://ru.wikipedia.org/wiki/1984_(роман)"},
    {"title": "Скотный двор - Джордж Оруэлл", "url": "https://ru.wikipedia.org/wiki/Скотный_двор"},
    {"title": "Маленький принц - Антуан де Сент-Экзюпери", "url": "https://ru.wikipedia.org/wiki/Маленький_принц"},
    {"title": "Три товарища - Эрих Мария Ремарк", "url": "https://ru.wikipedia.org/wiki/Три_товарища"},
    {"title": "Над пропастью во ржи - Дж. Сэлинджер", "url": "https://ru.wikipedia.org/wiki/Над_пропастью_во_ржи"},
    {"title": "Убить пересмешника - Харпер Ли", "url": "https://ru.wikipedia.org/wiki/Убить_пересмешника"},
    {"title": "Цветы для Элджернона - Дэниел Киз", "url": "https://ru.wikipedia.org/wiki/Цветы_для_Элджернона"},
    {"title": "Вино из одуванчиков - Рэй Брэдбери", "url": "https://ru.wikipedia.org/wiki/Вино_из_одуванчиков"},
    {"title": "451° по Фаренгейту - Рэй Брэдбери", "url": "https://ru.wikipedia.org/wiki/451°_по_Фаренгейту"},
]

def split_text_into_parts(text: str, max_chars: int = 1800) -> List[str]:
    """Разбивает текст на части по максимальному количеству символов"""
    parts = []
    while len(text) > max_chars:
        # Ищем место для разбиения
        split_point = text.rfind("\n\n", 0, max_chars)
        if split_point == -1:
            split_point = text.rfind("\n", 0, max_chars)
        if split_point == -1:
            split_point = text.rfind(". ", 0, max_chars)
        if split_point == -1:
            split_point = text.rfind(" ", 0, max_chars)
        if split_point == -1:
            split_point = max_chars

        parts.append(text[:split_point].rstrip())
        text = text[split_point:].lstrip()

    if text:
        parts.append(text)

    return parts

async def fetch_wikipedia_article(url: str) -> str:
    """Загружает и парсит статью из Wikipedia"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=15) as response:
                if response.status != 200:
                    return f"❌ Статья недоступна (код ошибки: {response.status})"

                html = await response.text()

        soup = BeautifulSoup(html, "lxml")

        # Специальная обработка для Wikipedia
        if "wikipedia.org" in url:
            # Ищем основной контент
            content = soup.find("div", {"id": "mw-content-text"})
            if not content:
                return "❌ Не удалось найти содержание статьи."

            # Удаляем ненужные элементы
            for selector in [
                ".toc", ".navbox", ".mw-empty-elt", ".thumb",
                ".reference", ".reflist", ".infobox", ".mw-editsection",
                ".hatnote", ".metadata", ".mw-stack", ".noprint"
            ]:
                for el in content.select(selector):
                    el.decompose()

            # Получаем текст
            text = content.get_text(separator="\n", strip=True)

            # Очищаем текст от лишних строк
            lines = []
            for line in text.splitlines():
                line = line.strip()
                if line and not line.startswith('[') and not line.endswith(']'):
                    lines.append(line)

            cleaned = "\n".join(lines)

            # Добавляем ссылку на полную статью
            if len(cleaned) > 10000:
                cleaned = cleaned[:10000] + f"\n\n📚 [Полная статья на Wikipedia]({url})"

            return cleaned

        return "❌ Неподдерживаемый формат страницы."

    except asyncio.TimeoutError:
        logger.error(f"Timeout при загрузке {url}")
        return "❌ Превышено время ожидания при загрузке статьи."
    except Exception as e:
        logger.error(f"Ошибка при загрузке статьи {url}: {e}")
        return "❌ Не удалось загрузить статью. Попробуйте позже."

def get_reader_keyboard(
    article_index: int,
    part_index: int,
    total_articles: int,
    has_bookmark: bool,
    total_parts: int
) -> InlineKeyboardMarkup:
    """Создает клавиатуру для навигации по книге"""
    buttons = []

    # Навигация по частям
    nav_row = []
    if part_index > 0:
        nav_row.append(InlineKeyboardButton(
            text="◀️ Пред. часть",
            callback_data=f"book:prev_part:{article_index}:{part_index}"
        ))
    if part_index + 1 < total_parts:
        nav_row.append(InlineKeyboardButton(
            text="След. часть ▶️",
            callback_data=f"book:next_part:{article_index}:{part_index}"
        ))
    if nav_row:
        buttons.append(nav_row)

    # Навигация по книгам
    book_nav_row = []
    if article_index > 0:
        book_nav_row.append(InlineKeyboardButton(
            text="⏪ Пред. книга",
            callback_data=f"book:prev_article:{article_index}"
        ))
    if article_index + 1 < total_articles:
        book_nav_row.append(InlineKeyboardButton(
            text="След. книга ⏩",
            callback_data=f"book:next_article:{article_index}"
        ))
    if book_nav_row:
        buttons.append(book_nav_row)

    # Управление закладками
    bookmark_row = []
    if has_bookmark:
        bookmark_row.append(InlineKeyboardButton(
            text="🔖 К закладке",
            callback_data="book:go_bookmark"
        ))
    bookmark_row.append(InlineKeyboardButton(
        text="📌 Удалить закладку" if has_bookmark else "🔖 Поставить закладку",
        callback_data="book:remove_bookmark" if has_bookmark else "book:set_bookmark"
    ))
    buttons.append(bookmark_row)

    # Кнопка возврата в меню
    buttons.append([InlineKeyboardButton(
        text="🏠 Главное меню",
        callback_data="book:main_menu"
    )])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def show_article(
    obj: Message | CallbackQuery,
    user_id: int,
    article_index: int,
    part_index: int = 0
) -> None:
    """Отображает статью пользователю"""
    try:
        if article_index < 0 or article_index >= len(ARTICLES):
            msg = "📖 Список книг закончился."
            if isinstance(obj, Message):
                await obj.answer(msg, reply_markup=main_menu)
            else:
                await obj.message.edit_text(msg, reply_markup=main_menu)

            user_reading_states.pop(user_id, None)
            return

        article = ARTICLES[article_index]

        # Отправляем уведомление о загрузке
        if isinstance(obj, CallbackQuery):
            await obj.answer("🔄 Загружаю статью...")

        # Загружаем текст статьи
        full_text = await fetch_wikipedia_article(article["url"])

        # Если статья не загрузилась
        if full_text.startswith("❌"):
            msg = (
                f"📚 *{escape_markdown(article['title'])}*\n\n"
                f"{escape_markdown(full_text)}"
            )

            kb = get_reader_keyboard(article_index, part_index, len(ARTICLES), False, 1)

            if isinstance(obj, Message):
                await obj.answer(msg, reply_markup=kb, parse_mode="MarkdownV2")
            else:
                await obj.message.edit_text(msg, reply_markup=kb, parse_mode="MarkdownV2")
            return

        # Разбиваем текст на части
        parts = split_text_into_parts(full_text)
        if part_index >= len(parts):
            part_index = len(parts) - 1

        current_part = parts[part_index]
        total_parts = len(parts)

        # Экранируем текст для MarkdownV2
        escaped_title = escape_markdown(article['title'])
        escaped_part = escape_markdown(current_part)

        # Формируем сообщение
        msg_parts = [
            f"📚 *{escaped_title}*",
            f"📖 Часть {part_index + 1} из {total_parts}",
            "",
            escaped_part
        ]

        msg = "\n".join(msg_parts)

        # Проверяем наличие закладки
        state = user_reading_states.get(user_id)
        has_bookmark = (
            state and
            state.bookmark_article is not None and
            state.bookmark_part is not None
        )

        kb = get_reader_keyboard(
            article_index,
            part_index,
            len(ARTICLES),
            has_bookmark,
            total_parts
        )

        # Отправляем сообщение
        if isinstance(obj, Message):
            await obj.answer(msg, reply_markup=kb, parse_mode="MarkdownV2")
        else:
            try:
                await obj.message.edit_text(msg, reply_markup=kb, parse_mode="MarkdownV2")
            except TelegramBadRequest as e:
                if "message is not modified" not in str(e):
                    raise

    except Exception as e:
        logger.error(f"Ошибка при показе статьи: {e}")
        error_msg = "❌ Произошла ошибка при загрузке статьи."

        if isinstance(obj, Message):
            await obj.answer(error_msg, reply_markup=main_menu)
        else:
            await obj.message.edit_text(error_msg, reply_markup=main_menu)

@router.message(F.text == "📖 Книги")
async def start_reader(message: Message):
    """Начинает чтение книг"""
    user_id = message.from_user.id

    # Создаем новое состояние чтения
    user_reading_states[user_id] = ReadingState(0, 0)

    await show_article(message, user_id, 0, 0)

@router.callback_query(F.data.startswith("book:next_part:"))
async def read_next_part(callback: CallbackQuery):
    """Переход к следующей части"""
    try:
        _, _, _, article_index, part_index = callback.data.split(":")
        article_index, part_index = int(article_index), int(part_index)
        user_id = callback.from_user.id

        state = user_reading_states.get(user_id)
        if not state:
            state = ReadingState(article_index, part_index)
            user_reading_states[user_id] = state

        # Загружаем текст для определения количества частей
        full_text = await fetch_wikipedia_article(ARTICLES[article_index]["url"])
        parts = split_text_into_parts(full_text)

        if part_index + 1 < len(parts):
            state.part_index = part_index + 1
            await show_article(callback, user_id, article_index, state.part_index)
        else:
            await callback.answer("📖 Это последняя часть статьи.", show_alert=True)

    except Exception as e:
        logger.error(f"Error in read_next_part: {e}")
        await callback.answer("❌ Произошла ошибка.", show_alert=True)

@router.callback_query(F.data.startswith("book:prev_part:"))
async def read_prev_part(callback: CallbackQuery):
    """Переход к предыдущей части"""
    try:
        _, _, _, article_index, part_index = callback.data.split(":")
        article_index, part_index = int(article_index), int(part_index)
        user_id = callback.from_user.id

        state = user_reading_states.get(user_id)
        if not state:
            state = ReadingState(article_index, part_index)
            user_reading_states[user_id] = state

        if part_index > 0:
            state.part_index = part_index - 1
            await show_article(callback, user_id, article_index, state.part_index)
        else:
            await callback.answer("📖 Это первая часть статьи.", show_alert=True)

    except Exception as e:
        logger.error(f"Error in read_prev_part: {e}")
        await callback.answer("❌ Произошла ошибка.", show_alert=True)

@router.callback_query(F.data.startswith("book:next_article:"))
async def read_next_article(callback: CallbackQuery):
    """Переход к следующей книге"""
    try:
        _, _, _, article_index = callback.data.split(":")
        article_index = int(article_index)
        user_id = callback.from_user.id

        state = user_reading_states.get(user_id)
        if not state:
            state = ReadingState(article_index, 0)
            user_reading_states[user_id] = state

        if article_index + 1 < len(ARTICLES):
            state.article_index = article_index + 1
            state.part_index = 0
            await show_article(callback, user_id, state.article_index, 0)
        else:
            await callback.answer("📖 Это последняя книга в списке.", show_alert=True)

    except Exception as e:
        logger.error(f"Error in read_next_article: {e}")
        await callback.answer("❌ Произошла ошибка.", show_alert=True)

@router.callback_query(F.data.startswith("book:prev_article:"))
async def read_prev_article(callback: CallbackQuery):
    """Переход к предыдущей книге"""
    try:
        _, _, _, article_index = callback.data.split(":")
        article_index = int(article_index)
        user_id = callback.from_user.id

        state = user_reading_states.get(user_id)
        if not state:
            state = ReadingState(article_index, 0)
            user_reading_states[user_id] = state

        if article_index > 0:
            state.article_index = article_index - 1
            state.part_index = 0
            await show_article(callback, user_id, state.article_index, 0)
        else:
            await callback.answer("📖 Это первая книга в списке.", show_alert=True)

    except Exception as e:
        logger.error(f"Error in read_prev_article: {e}")
        await callback.answer("❌ Произошла ошибка.", show_alert=True)

@router.callback_query(F.data == "book:set_bookmark")
async def set_bookmark(callback: CallbackQuery):
    """Установка закладки"""
    user_id = callback.from_user.id
    state = user_reading_states.get(user_id)

    if state:
        state.bookmark_article = state.article_index
        state.bookmark_part = state.part_index
        await callback.answer("🔖 Закладка установлена!", show_alert=True)
    else:
        await callback.answer("❌ Сессия чтения не найдена.", show_alert=True)

@router.callback_query(F.data == "book:remove_bookmark")
async def remove_bookmark(callback: CallbackQuery):
    """Удаление закладки"""
    user_id = callback.from_user.id
    state = user_reading_states.get(user_id)

    if state:
        state.bookmark_article = None
        state.bookmark_part = None
        await callback.answer("📌 Закладка удалена!", show_alert=True)

        # Обновляем клавиатуру
        has_bookmark = False
        kb = get_reader_keyboard(
            state.article_index,
            state.part_index,
            len(ARTICLES),
            has_bookmark,
            1  # Это будет обновлено в show_article
        )
        await callback.message.edit_reply_markup(reply_markup=kb)
    else:
        await callback.answer("❌ Сессия чтения не найдена.", show_alert=True)

@router.callback_query(F.data == "book:go_bookmark")
async def go_to_bookmark(callback: CallbackQuery):
    """Переход к закладке"""
    user_id = callback.from_user.id
    state = user_reading_states.get(user_id)

    if state and state.bookmark_article is not None and state.bookmark_part is not None:
        state.article_index = state.bookmark_article
        state.part_index = state.bookmark_part
        await show_article(callback, user_id, state.article_index, state.part_index)
    else:
        await callback.answer("🔖 Нет активной закладки.", show_alert=True)

@router.callback_query(F.data == "book:main_menu")
async def back_to_main_from_books(callback: CallbackQuery):
    """Возврат в главное меню из книг"""
    user_id = callback.from_user.id
    user_reading_states.pop(user_id, None)  # Очищаем состояние чтения

    await callback.message.edit_text(
        "📚 Вы вернулись в главное меню.",
        reply_markup=main_menu
    )

@router.message(F.text == "⬅️ Назад")
async def back_to_main(message: Message):
    """Возврат в главное меню"""
    user_id = message.from_user.id
    user_reading_states.pop(user_id, None)  # Очищаем состояние чтения

    await message.answer(
        "🏠 Главное меню:",
        reply_markup=main_menu
    )