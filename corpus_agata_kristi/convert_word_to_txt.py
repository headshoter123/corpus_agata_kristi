from docx import Document
import os

# Допустим, все файлы Word лежат в папке word_songs,
# и каждый файл назван как "Альбом - Песня.docx"
source_dir = 'word_songs'
target_dir = 'data'

for filename in os.listdir(source_dir):
    if not filename.endswith('.docx'):
        continue
    # Парсим название: "Альбом - Песня.docx"
    base = os.path.splitext(filename)[0]
    parts = base.split(' - ', 1)
    if len(parts) == 2:
        album, title = parts
    else:
        # если формат другой, обработайте отдельно
        album = "Неизвестный альбом"
        title = base

    # Читаем текст
    doc = Document(os.path.join(source_dir, filename))
    text = '\n'.join([para.text for para in doc.paragraphs])

    # Создаём папку альбома
    album_path = os.path.join(target_dir, album)
    os.makedirs(album_path, exist_ok=True)

    # Сохраняем txt
    txt_path = os.path.join(album_path, title + '.txt')
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(text)

    print(f"Конвертирован: {album} — {title}")

print("Готово! Теперь можно запускать import_data.py")