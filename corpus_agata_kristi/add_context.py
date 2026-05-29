import sqlite3
import re
from docx import Document

DB_NAME = 'corpus.db'
WORD_FILE = r'C:\Users\pav-2\PycharmProjects\corpus_agata_kristi\word_songs\pesni.docx'  # ← укажите свой путь

def normalize_title(title):
    """Приведение названия к единому виду для сравнения."""
    return re.sub(r'[^\w\s]', '', title).replace(' ', '').lower()

# Читаем Word, строим словарь: нормализованное_название → список строк песни
doc = Document(WORD_FILE)
song_lyrics = {}
current_song = None
for para in doc.paragraphs:
    text = para.text.strip()
    if not text:
        continue
    runs = para.runs
    # Если весь абзац жирный – это название песни
    if runs and all(run.bold for run in runs):
        current_song = text
        song_lyrics[current_song] = []
    else:
        if current_song:
            song_lyrics[current_song].append(text)

print(f"Найдено песен в Word: {len(song_lyrics)}")

# Подключаем базу
conn = sqlite3.connect(DB_NAME)
c = conn.cursor()

# Добавляем столбец context, если его нет
try:
    c.execute("ALTER TABLE tokens ADD COLUMN context TEXT")
    print("Столбец context добавлен.")
except sqlite3.OperationalError:
    print("Столбец context уже существует.")

# Получаем список песен из базы: id, title
c.execute("SELECT id, title FROM songs")
db_songs = c.fetchall()

# Строим нормализованный словарь: id песни → оригинальное название из Word
id_to_word_title = {}
for song_id, db_title in db_songs:
    norm_db = normalize_title(db_title)
    for word_title in song_lyrics:
        if normalize_title(word_title) == norm_db:
            id_to_word_title[song_id] = word_title
            break

print(f"Сопоставлено песен с базой: {len(id_to_word_title)}")

# Для каждой песни заполняем контекст
updated = 0
for song_id, word_title in id_to_word_title.items():
    lines = song_lyrics[word_title]   # список строк песни
    # Собираем все слова с сохранением номера строки
    word_positions = []   # каждый элемент: (номер_строки, текст_строки, слово)
    for line_idx, line in enumerate(lines):
        # Ищем только русские слова
        words_in_line = re.findall(r'\b[а-яё]+\b', line.lower())
        for w in words_in_line:
            word_positions.append((line_idx, line, w))

    # Получаем все токены этой песни, упорядоченные по позиции
    c.execute("SELECT id, position, word FROM tokens WHERE song_id = ? ORDER BY position", (song_id,))
    tokens = c.fetchall()

    # Создаём копию списка слов для последовательного обхода
    # Будем идти по токенам и связывать их с правильной строкой
    pos = 0   # текущая позиция в word_positions
    for token_id, token_pos, token_word in tokens:
        # token_pos – это позиция слова в песне (начинается с 1)
        # в word_positions индексация с 0, но token_pos-1 может не совпадать,
        # если порядок слов в Excel и в Word различается (что маловероятно, но предусмотрим).
        # Более надёжно: ищем слово, начиная с текущего pos
        found = False
        # Ищем слово token_word (без учёта регистра) в word_positions, начиная с pos
        for i in range(pos, len(word_positions)):
            line_idx, line_text, w = word_positions[i]
            if w == token_word.lower():
                # Это наше слово – обновляем контекст
                c.execute("UPDATE tokens SET context = ? WHERE id = ?", (line_text, token_id))
                updated += 1
                pos = i + 1   # следующий поиск начнём после найденного слова
                found = True
                break
        if not found:
            # Если не нашли – запасной вариант: поиск по всем строкам (как раньше)
            for line in lines:
                if re.search(r'\b' + re.escape(token_word) + r'\b', line, re.IGNORECASE):
                    c.execute("UPDATE tokens SET context = ? WHERE id = ?", (line, token_id))
                    updated += 1
                    break

conn.commit()
conn.close()
print(f"Обновлено токенов: {updated}")
print("Контекст успешно обновлён!")