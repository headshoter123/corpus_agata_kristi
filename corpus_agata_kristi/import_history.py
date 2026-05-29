import sqlite3
import re
from docx import Document

DB_NAME = 'corpus.db'
# Укажите путь к вашему Word-файлу с историей
WORD_FILE = r'C:\Users\pav-2\PycharmProjects\corpus_agata_kristi\word_songs\history.docx'

def parse_history(docx_path):
    """Извлекает из Word разделы: заголовок (жирный) и следующий за ним текст."""
    doc = Document(docx_path)
    sections = []
    current_title = None
    current_text_lines = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        # Если все runs жирные — это заголовок
        runs = para.runs
        if runs and all(run.bold for run in runs):
            # Сохраняем предыдущий раздел, если он был
            if current_title is not None:
                sections.append((current_title, '\n'.join(current_text_lines)))
            current_title = text
            current_text_lines = []
        else:
            if current_title is not None:
                current_text_lines.append(text)

    # Добавляем последний раздел
    if current_title is not None:
        sections.append((current_title, '\n'.join(current_text_lines)))

    return sections

def create_history_table(conn):
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    photo TEXT
                )''')
    conn.commit()

def import_to_db(conn, sections):
    c = conn.cursor()
    c.execute('DELETE FROM history')  # очищаем старые записи
    for title, content in sections:
        photo = None
        # Ищем метку [photo: filename.jpg] в заголовке или начале текста
        match = re.search(r'\[photo:\s*([^\]]+)\]', title)
        if match:
            photo = match.group(1).strip()
            title = re.sub(r'\s*\[photo:\s*[^\]]+\]', '', title).strip()
        else:
            match = re.search(r'\[photo:\s*([^\]]+)\]', content)
            if match:
                photo = match.group(1).strip()
                content = re.sub(r'\s*\[photo:\s*[^\]]+\]\s*', '', content, 1)

        c.execute('INSERT INTO history (title, content, photo) VALUES (?, ?, ?)',
                  (title, content, photo))
    conn.commit()

def main():
    sections = parse_history(WORD_FILE)
    print(f"Найдено разделов: {len(sections)}")
    conn = sqlite3.connect(DB_NAME)
    create_history_table(conn)
    import_to_db(conn, sections)
    conn.close()
    print("История успешно импортирована в базу данных!")

if __name__ == '__main__':
    main()