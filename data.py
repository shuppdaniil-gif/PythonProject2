import json

DATA_FILE = "data.json"

def get_films(file_path: str = DATA_FILE, film_id: int | None = None):
    with open(file_path, 'r', encoding='utf-8') as fp:
        films_data = json.load(fp)
    films = films_data.get("films", [])
    if film_id is not None:
        for film in films:
            if film['id'] == film_id:
                return film
        return None
    return films

def add_film(film: dict, file_path: str = DATA_FILE) -> None:
    films = get_films(file_path)
    # Генеруємо id для нового фільму
    if films:
        max_id = max(f['id'] for f in films)
        film['id'] = max_id + 1
    else:
        film['id'] = 0
    films.append(film)
    save_films(films, file_path)

def save_films(films_list: list, file_path: str = DATA_FILE):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump({"films": films_list}, f, ensure_ascii=False, indent=4)

def delete_film(film_id: int, file_path: str = DATA_FILE):
    films = get_films(file_path)
    for i, film in enumerate(films):
        if film['id'] == film_id:
            deleted = films.pop(i)
            save_films(films, file_path)
            return deleted
    return None
