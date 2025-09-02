import asyncio
import logging
import sys
#import unittest
#from os import getenv

from aiogram import Bot, Dispatcher, html
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import F
from aiogram.utils.keyboard import InlineKeyboardBuilder

from data import get_films, add_film, save_films, delete_film
from models import Film
from keyboards import films_keyboard_markup, FilmCallback
from commands import (
    FILMS_BOT_COMMAND,
    START_BOT_COMMAND,
    CREATE_FILM_BOT_COMMAND,
    DELETE_FILM_BOT_COMMAND,
    SEARCH_BY_ACTOR_BOT_COMMAND,
    FILTER_FILMS_BOT_COMMAND
)
from config import BOT_TOKEN as TOKEN

# Налаштування логів
logging.basicConfig(
    filename='bot.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# --- Створюємо бота та диспетчер ---
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())


# --- Стан для створення фільму ---
class FilmForm(StatesGroup):
    name = State()
    description = State()
    rating = State()
    genre = State()
    actors = State()
    poster = State()


# --- Стан для рейтингу фільму ---
class MovieRatingStates(StatesGroup):
    rate_query = State()
    set_rating = State()


class SearchByActor(StatesGroup):
    actor_name = State()


class FilterFilms(StatesGroup):
    criteria = State()


# --- Клавіатура для видалення фільмів ---
def delete_films_keyboard(films):
    builder = InlineKeyboardBuilder()
    for idx, film in enumerate(films):
        builder.button(text=film["name"], callback_data=f"delete:{idx}")
    builder.adjust(1)
    return builder.as_markup()

# --- Команда /start ---
@dp.message(Command("start"))
async def command_start_handler(message: Message):
    await message.answer(f"Hello, {html.bold(message.from_user.full_name)}!")

@dp.message(Command("delete_film"))
async def cmd_delete_film(message: Message):
    films = get_films()
    if not films:
        await message.answer("Немає фільмів для видалення.")
        return
    await message.answer("Виберіть фільм для видалення:", reply_markup=delete_films_keyboard(films))

@dp.callback_query(F.data.startswith("delete:"))
async def delete_callback(callback: CallbackQuery):
    idx = int(callback.data.split(":")[1])
    deleted = delete_film(idx)
    if deleted:
        await callback.message.edit_text(f"Фільм '{deleted['name']}' видалено")
    else:
        await callback.message.edit_text("Помилка при видаленні")
    await callback.answer()

@dp.message(Command("search_by_actor"))
async def search_by_actor(message: Message, state: FSMContext):
    await message.answer("Введіть ім'я актора для пошуку:")
    await state.set_state(SearchByActor.actor_name)

@dp.message(Command("filter_films"))
async def filter_films(message: Message, state: FSMContext):
    await message.answer("Введіть жанр і мінімальний рейтинг через кому (наприклад: Fantasy, 7):")
    await state.set_state(FilterFilms.criteria)

# --- Команда /create_film ---
@dp.message(Command("create_film"))
async def film_create(message: Message, state: FSMContext) -> None:
    await state.set_state(FilmForm.name)
    await message.answer("Введіть назву фільму:", reply_markup=ReplyKeyboardRemove())

@dp.message(FilmForm.name)
async def film_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(FilmForm.description)
    await message.answer("Введіть опис фільму:")

@dp.message(FilmForm.description)
async def film_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(FilmForm.rating)
    await message.answer("Введіть рейтинг фільму:")

@dp.message(FilmForm.rating)
async def film_rating(message: Message, state: FSMContext):
    await state.update_data(rating=message.text)
    await state.set_state(FilmForm.genre)
    await message.answer("Введіть жанр фільму:")

@dp.message(FilmForm.genre)
async def film_genre(message: Message, state: FSMContext):
    await state.update_data(genre=message.text)
    await state.set_state(FilmForm.actors)
    await message.answer("Введіть акторів через кому:")

@dp.message(FilmForm.actors)
async def film_actors(message: Message, state: FSMContext):
    await state.update_data(actors=message.text.split(","))
    await state.set_state(FilmForm.poster)
    await message.answer("Вставте посилання на постер:")

@dp.message(FilmForm.poster)
async def film_poster(message: Message, state: FSMContext):
    await state.update_data(poster=message.text)
    data = await state.get_data()
    try:
        film = Film(**data)  # створюємо об'єкт Pydantic
        add_film(film.model_dump())  # додаємо у JSON з унікальним id
        await message.answer(f"Фільм {film.name} успішно додано!")
    except Exception as e:
        await message.answer("Сталася помилка при створенні фільму")
        logging.error(f"Помилка створення фільму: {e}")
    finally:
        await state.clear()


@dp.message(SearchByActor.actor_name)
async def actor_search_result(message: Message, state: FSMContext):
    actor_name = message.text.lower()
    films_list = get_films()
    found = [film['name'] for film in films_list if any(actor_name in a.lower() for a in film.get('actors', []))]

    if found:
        await message.answer(f"Фільми з актором {message.text}:\n" + "\n".join(found))
    else:
        await message.answer(f"Фільми з актором {message.text} не знайдено.")

    await state.clear()

@dp.message(FilterFilms.criteria)
async def filter_result(message: Message, state: FSMContext):
    try:
        data = message.text.split(",")
        if len(data) != 2:
            await message.answer("Будь ласка, введіть жанр і рейтинг через кому (наприклад: Fantasy, 7.1)")
            return

        input_genre = data[0].strip().lower()
        try:
            input_rating = float(data[1].strip())
        except ValueError:
            await message.answer("Рейтинг повинен бути числом. Спробуйте ще раз.")
            return

        filtered = []
        for f in get_films():
            f_genre = f.get('genre', '').lower()
            f_rating = float(f.get('rating', 0))

            if input_genre == f_genre and input_rating == f_rating:
                filtered.append(f['name'])

        if filtered:
            await message.answer("Знайдені фільми:\n" + "\n".join(filtered))
        else:
            await message.answer("Фільмів за цими критеріями не знайдено.")

    finally:
        await state.clear()

# --- Команда /films ---
@dp.message(Command("films"))
async def command_films_handler(message: Message) -> None:
    films_list = get_films()
    keyboard = films_keyboard_markup(films_list)
    await message.answer(
        "Перелік фільмів. Натисніть на назву фільму для деталей.",
        reply_markup=keyboard
    )

# --- Клік по фільму ---
@dp.callback_query(FilmCallback.filter())
async def callback_film(callback: CallbackQuery, callback_data: FilmCallback):
    film_id = int(callback_data.id)
    film_data = get_films(film_id=film_id)
    if not film_data:
        await callback.message.answer("Фільм не знайдено.")
        return

    film = Film(**film_data)
    text = f"Фільм: {film.name}\n" \
           f"Опис: {film.description}\n" \
           f"Рейтинг: {film.rating}\n" \
           f"Жанр: {film.genre}\n" \
           f"Актори: {', '.join(film.actors)}\n"

    await callback.message.answer_photo(
        caption=text,
        photo=f"{film.poster}"
    )

@dp.message(MovieRatingStates.rate_query)
async def get_rate_query(message: Message, state: FSMContext):
    films_list = get_films()
    film_to_rate = message.text.lower()
    for film in films_list:
        if film_to_rate == film['name'].lower():
            await state.update_data(film=film)
            await message.reply("Введіть рейтинг від 1 до 10:")
            await state.set_state(MovieRatingStates.set_rating)
            return
    await message.reply("Фільм не знайдено.")
    await state.clear()

@dp.message(MovieRatingStates.set_rating)
async def set_rating(message: Message, state: FSMContext):
    data = await state.get_data()
    film = data['film']
    try:
        rating = int(message.text)
        if 1 <= rating <= 10:
            film['rating'] = rating
            films_list = get_films()
            save_films(films_list)
            await message.reply(f"Рейтинг для '{film['name']}' оновлено на {rating}.")
            await state.clear()
        else:
            await message.reply("Введіть рейтинг від 1 до 10.")
    except ValueError:
        await message.reply("Введіть число.")


# --- Команда /recommend_movie ---
@dp.message(Command("recommend_movie"))
async def recommend_movie(message: Message):
    logging.info(f"User {message.from_user.username} викликав команду /recommend_movie")
    films_list = get_films()
    rated_films = [film for film in films_list if film.get('rating') is not None]
    if rated_films:
        recommended = max(rated_films, key=lambda film: film['rating'])
        await message.reply(
            f"Рекомендуємо переглянути: {recommended['name']} - {recommended['description']} (Рейтинг: {recommended['rating']})"
        )
    else:
        await message.reply("Немає фільмів з рейтингом для рекомендації.")


# --- Ехо для всіх інших повідомлень ---
@dp.message()
async def echo_handler(message: Message):
    try:
        await message.send_copy(chat_id=message.chat.id)
    except TypeError:
        await message.answer("Nice try!")


# class TestFilmFunctions(unittest.TestCase):
#     def setUp(self):
#         self.test_film = {"name": "Test Movie", "actors": ["John Doe"], "genre": "Comedy", "rating": 5}
#
#     def test_add_film(self):
#         films_before = get_films()
#         add_film(self.test_film)
#         films_after = get_films()
#         self.assertEqual(len(films_after), len(films_before) + 1)
#
#     def test_delete_film(self):
#         add_film(self.test_film)
#         films = get_films()
#         idx = next(i for i, f in enumerate(films) if f['name'] == "Test Movie")
#         deleted = delete_film(idx)
#         self.assertEqual(deleted['name'], "Test Movie")
#
#     def test_search_actor(self):
#         add_film(self.test_film)
#         films = get_films()
#         found = [f['name'] for f in films if any("john doe" in a.lower() for a in f['actors'])]
#         self.assertIn("Test Movie", found)


# --- Головна функція ---
async def main():
    await bot.set_my_commands([
        FILMS_BOT_COMMAND,
        START_BOT_COMMAND,
        CREATE_FILM_BOT_COMMAND,
        DELETE_FILM_BOT_COMMAND,
        SEARCH_BY_ACTOR_BOT_COMMAND,
        FILTER_FILMS_BOT_COMMAND
    ])
    print("Start polling...")
    logging.info("Start polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())