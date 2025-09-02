# commands.py - модуль в якому оголошені всі необхідні команди(та їх фільтри)
from aiogram.filters import Command
from aiogram.types.bot_command import BotCommand

FILMS_COMMAND = Command('films')
START_COMMAND = Command('start')
CREATE_FILM_COMMAND = Command('create_film')
DELETE_FILM_COMMAND = Command('delete_film')
SEARCH_BY_ACTOR_COMMAND = Command('search_by_actor')
FILTER_FILMS_COMMAND = Command('filter_films')

FILMS_BOT_COMMAND = BotCommand(command='films', description="Перегляд списку фільмів")
START_BOT_COMMAND = BotCommand(command='start', description="Почати розмову")
CREATE_FILM_BOT_COMMAND = BotCommand(command='create_film', description="Створити новий фільм")
DELETE_FILM_BOT_COMMAND = BotCommand(command='delete_film', description="Видалити фільм")
SEARCH_BY_ACTOR_BOT_COMMAND = BotCommand(command='search_by_actor', description="Знайти фільм по актору")
FILTER_FILMS_BOT_COMMAND = BotCommand(command='filter_films', description="Фільтрувати фільми за жанром і роком")