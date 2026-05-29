import sqlite3
import json
import pandas as pd
import os
import re

# ============ НАСТРОЙКИ ============
DB_NAME = 'corpus.db'
EXCEL_FILE_PATH = r'C:\Users\pav-2\PycharmProjects\corpus_agata_kristi\word_songs\agata_kristi_morphology.xlsx'
# ===================================

RUSSIAN_TAGS = {
    # Части речи
    'СУЩ': 'pos', 'ГЛАГ': 'pos', 'ГЛ': 'pos',
    'ПРИЛ': 'pos', 'НАР': 'pos', 'МЕСТ': 'pos',
    'ЧИСЛ': 'pos', 'ПРЕДЛ': 'pos', 'СОЮЗ': 'pos', 'ЧАСТ': 'pos', 'МЕЖД': 'pos',
    'ИНФ': 'pos',
    'Н': 'pos', 'Г': 'pos', 'П': 'pos', 'МС': 'pos', 'Ч': 'pos',
    # Новые части речи
    'КОМП': 'pos',      # компаратив
    'ПРИЧ': 'pos',      # причастие
    'ДЕЕПР': 'pos',     # деепричастие
    'ПР': 'pos',        # предлог
    'НЕИЗВ': 'pos',     # неизвестно
    # Число
    'ед': 'number', 'мн': 'number',
    # Род
    'мр': 'gender', 'жр': 'gender', 'ср': 'gender',
    # Падеж
    'им': 'case', 'рд': 'case', 'дт': 'case', 'вн': 'case',
    'тв': 'case', 'пр': 'case', 'зв': 'case',
    # Время
    'нст': 'tense', 'наст': 'tense', 'прш': 'tense', 'прош': 'tense', 'буд': 'tense',
    # Лицо
    '1л': 'person', '2л': 'person', '3л': 'person',
    # Вид
    'сов': 'aspect', 'несов': 'aspect',
    # Наклонение
    'изъяв': 'mood', 'повел': 'mood', 'сосл': 'mood',
    # Залог
    'действ': 'voice', 'страд': 'voice',
    # Одушевлённость
    'од': 'animacy', 'неод': 'animacy', 'одуш': 'animacy', 'неодуш': 'animacy',
    # Переходность
    'перех': 'transitivity', 'неперех': 'transitivity',
    # Анафоричность
    'анаф': 'anaphoricity',
    # Качественность
    'кач': 'quality',
    # Возвратность (игнорируем)
    'возвр': None, 'невозвр': None,
}

def parse_features_string(features_str):
    result = {}
    if not isinstance(features_str, str):
        return result
    tags = [tag.strip() for tag in re.split(r'[,\s]+', features_str) if tag.strip()]
    for tag in tags:
        if tag in RUSSIAN_TAGS:
            field = RUSSIAN_TAGS[tag]
            if field and field not in result:
                result[field] = tag
    return result

def normalize_title(title):
    if not isinstance(title, str):
        return ""
    title = re.sub(r'[^\w\s]', '', title)
    title = title.replace(' ', '').lower()
    return title

def load_album_data_from_json(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        album_dict = json.load(f)
    albums = []
    for album_name, songs in album_dict.items():
        albums.append({'album_name': album_name, 'songs': [title for title in songs]})
    return albums

def create_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS albums (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE)''')
    c.execute('''CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    album_id INTEGER,
                    title TEXT NOT NULL,
                    artist TEXT DEFAULT 'Агата Кристи',
                    lyrics TEXT DEFAULT '',
                    FOREIGN KEY (album_id) REFERENCES albums(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS tokens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    song_id INTEGER NOT NULL,
                    position INTEGER NOT NULL,
                    word TEXT NOT NULL,
                    lemma TEXT NOT NULL,
                    pos TEXT,
                    tense TEXT,
                    number TEXT,
                    gender TEXT,
                    "case" TEXT,
                    aspect TEXT,
                    person TEXT,
                    mood TEXT,
                    voice TEXT,
                    animacy TEXT,
                    transitivity TEXT,
                    anaphoricity TEXT,
                    quality TEXT,
                    context TEXT,
                    FOREIGN KEY (song_id) REFERENCES songs(id))''')
    conn.commit()
    return conn

def import_data():
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
        print(f"Старая база {DB_NAME} удалена.")

    print("=== НАЧАЛО ИМПОРТА ===")

    # 1. JSON с альбомами и песнями
    try:
        albums_data = load_album_data_from_json('album_data.json')
        print(f"JSON загружен. Альбомов: {len(albums_data)}")
    except FileNotFoundError:
        print("ОШИБКА: album_data.json не найден в корне проекта.")
        return

    conn = create_db()
    c = conn.cursor()

    # 2. Вставляем альбомы и песни из JSON
    album_id_map = {}
    for album in albums_data:
        c.execute('INSERT INTO albums (name) VALUES (?)', (album['album_name'],))
        alb_id = c.lastrowid
        for title in album['songs']:
            if not title:
                continue
            c.execute('INSERT INTO songs (album_id, title) VALUES (?, ?)', (alb_id, title))
            song_id = c.lastrowid
            norm = normalize_title(title)
            album_id_map[norm] = song_id
    conn.commit()
    print(f"Песен из JSON добавлено: {len(album_id_map)}")

    # 3. Читаем Excel
    if not EXCEL_FILE_PATH:
        print("Путь к Excel не указан. Токены не будут загружены.")
        conn.close()
        return

    try:
        df = pd.read_excel(EXCEL_FILE_PATH, header=None, dtype=str)
        print(f"Excel прочитан. Строк: {len(df)}")
    except Exception as e:
        print(f"ОШИБКА чтения Excel: {e}")
        conn.close()
        return

    if df.shape[1] < 4:
        print("ОШИБКА: в Excel должно быть минимум 4 колонки.")
        conn.close()
        return

    df.columns = ['song', 'word', 'lemma', 'features'] + list(df.columns[4:])

    # Удаляем возможный заголовок
    first_cell = str(df.iloc[0]['song']).strip().lower()
    if first_cell in ['песня', 'song']:
        df = df.iloc[1:]
        print("Заголовок пропущен.")

    # Минимальная подготовка
    df['song'] = df['song'].fillna('').astype(str).str.strip()
    # Заменяем пустые строки на NaN для корректной работы ffill
    df['song'] = df['song'].replace('', pd.NA)
    df['song'] = df['song'].ffill()
    df['song'] = df['song'].fillna('Неизвестная песня')

    df['word'] = df['word'].fillna('').astype(str).str.strip().str.lower()
    df['lemma'] = df['lemma'].fillna('').astype(str).str.strip()

    # Создаём «Неизвестный альбом»
    unknown_album_id = None
    def get_unknown_album_id():
        nonlocal unknown_album_id
        if unknown_album_id is None:
            c.execute("SELECT id FROM albums WHERE name = 'Неизвестный альбом'")
            row = c.fetchone()
            if row:
                unknown_album_id = row[0]
            else:
                c.execute("INSERT INTO albums (name) VALUES ('Неизвестный альбом')")
                unknown_album_id = c.lastrowid
                conn.commit()
        return unknown_album_id

    position_counter = {}
    not_found_songs = set()
    skipped_empty_word = 0

    for idx, row in df.iterrows():
        song_title = row['song']
        word = row['word']
        if not word:
            skipped_empty_word += 1
            continue

        lemma = row['lemma'] if row['lemma'] else word
        features_str = row['features'] if isinstance(row['features'], str) else ''
        features = parse_features_string(features_str)

        # Ищем песню
        norm_title = normalize_title(song_title)
        song_id = album_id_map.get(norm_title)
        if song_id is None:
            c.execute("SELECT id FROM songs WHERE title = ? AND album_id = ?",
                      (song_title, get_unknown_album_id()))
            existing = c.fetchone()
            if existing:
                song_id = existing[0]
            else:
                c.execute("INSERT INTO songs (album_id, title) VALUES (?, ?)",
                          (get_unknown_album_id(), song_title))
                song_id = c.lastrowid
                conn.commit()
            album_id_map[norm_title] = song_id
            not_found_songs.add(song_title)

        position_counter[song_id] = position_counter.get(song_id, 0) + 1
        pos_num = position_counter[song_id]

        c.execute('''INSERT INTO tokens 
                    (song_id, position, word, lemma, pos, tense, number, gender, "case",
                     aspect, person, mood, voice, animacy, transitivity, anaphoricity, quality, context)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                  (song_id, pos_num, word, lemma,
                   features.get('pos'), features.get('tense'), features.get('number'),
                   features.get('gender'), features.get('case'), features.get('aspect'),
                   features.get('person'), features.get('mood'), features.get('voice'),
                   features.get('animacy'), features.get('transitivity'), features.get('anaphoricity'),
                   features.get('quality'), None))   # контекст будет заполнен позже

    conn.commit()
    total_tokens = sum(position_counter.values())
    print(f"\nДобавлено токенов: {total_tokens}")
    if skipped_empty_word:
        print(f"Пропущено строк с пустым словом: {skipped_empty_word}")
    if not_found_songs:
        print(f"Песен, не найденных в JSON (добавлены в «Неизвестный альбом»): {len(not_found_songs)}")
        print("Примеры:", list(not_found_songs)[:10])
    else:
        print("Все песни из Excel успешно сопоставлены с JSON.")

    conn.close()
    print("Импорт успешно завершён.")

if __name__ == '__main__':
    import_data()