from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData

# Клас Callback для кнопок
class FilmCallback(CallbackData, prefix="film", sep=";"):
    id: int
    name: str

# Функція для створення клавіатури
def films_keyboard_markup(films_list: list[dict]):
    builder = InlineKeyboardBuilder()

    for film_data in films_list:
        callback_data = FilmCallback(id=int(film_data['id']), name=film_data['name'])
        builder.button(
            text=film_data['name'],
            callback_data=callback_data.pack()
        )

    builder.adjust(1, repeat=True)
    return builder.as_markup()

