from flask import Flask, render_template, request, g
import sqlite3
import math
import re

app = Flask(__name__)
DATABASE = 'corpus.db'

TAG_LABELS = {
    'СУЩ': 'Существительное', 'ГЛАГ': 'Глагол', 'ГЛ': 'Глагол',
    'ПРИЛ': 'Прилагательное', 'НАР': 'Наречие', 'МЕСТ': 'Местоимение',
    'ЧИСЛ': 'Числительное', 'ПРЕДЛ': 'Предлог', 'СОЮЗ': 'Союз',
    'ЧАСТ': 'Частица', 'МЕЖД': 'Междометие', 'ИНФ': 'Инфинитив',
    'КОМП': 'Компаратив', 'ПРИЧ': 'Причастие', 'ДЕЕПР': 'Деепричастие',
    'ПР': 'Предлог', 'НЕИЗВ': 'Иноязычное слово',
    'Н': 'Наречие', 'Г': 'Глагол', 'П': 'Прилагательное',
    'МС': 'Местоимение', 'Ч': 'Числительное',
    'ед': 'Единственное', 'мн': 'Множественное',
    'мр': 'Мужской', 'жр': 'Женский', 'ср': 'Средний',
    'им': 'Именительный', 'рд': 'Родительный', 'дт': 'Дательный',
    'вн': 'Винительный', 'тв': 'Творительный', 'пр': 'Предложный',
    'зв': 'Звательный',
    'нст': 'Настоящее', 'наст': 'Настоящее', 'прш': 'Прошедшее',
    'прош': 'Прошедшее', 'буд': 'Будущее',
    '1л': 'Первое', '2л': 'Второе', '3л': 'Третье',
    'сов': 'Совершенный', 'несов': 'Несовершенный',
    'изъяв': 'Изъявительное', 'повел': 'Повелительное', 'сосл': 'Сослагательное',
    'действ': 'Действительный', 'страд': 'Страдательный',
    'од': 'Одушевлённое', 'неод': 'Неодушевлённое',
    'одуш': 'Одушевлённое', 'неодуш': 'Неодушевлённое',
    'перех': 'Переходный', 'неперех': 'Непереходный',
    'анаф': 'Анафорическое',
    'кач': 'Качественное',
}

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def get_distinct_values(column):
    db = get_db()
    cur = db.execute(f'SELECT DISTINCT "{column}" FROM tokens WHERE "{column}" IS NOT NULL ORDER BY "{column}"')
    return [row[0] for row in cur.fetchall()]

# Новая главная страница
@app.route('/')
def home():
    return render_template('home.html')

# Поисковая страница (бывшая index)
@app.route('/corpus')
def corpus():
    db = get_db()
    albums = db.execute('SELECT id, name FROM albums ORDER BY name').fetchall()
    songs_list = db.execute('''
        SELECT s.id, s.title, a.name
        FROM songs s
        JOIN albums a ON s.album_id = a.id
        WHERE s.id IN (SELECT DISTINCT song_id FROM tokens)
        ORDER BY a.name, s.title
    ''').fetchall()
    token_count = db.execute('SELECT COUNT(*) FROM tokens').fetchone()[0]
    filters = {
        'pos': get_distinct_values('pos'),
        'tense': get_distinct_values('tense'),
        'number': get_distinct_values('number'),
        'gender': get_distinct_values('gender'),
        'case': get_distinct_values('case'),
        'aspect': get_distinct_values('aspect'),
        'person': get_distinct_values('person'),
        'mood': get_distinct_values('mood'),
        'voice': get_distinct_values('voice'),
        'animacy': get_distinct_values('animacy'),
        'transitivity': get_distinct_values('transitivity'),
        'anaphoricity': get_distinct_values('anaphoricity'),
        'quality': get_distinct_values('quality')
    }
    return render_template('corpus.html', albums=albums, songs_list=songs_list,
                           filters=filters, token_count=token_count,
                           tag_labels=TAG_LABELS)

@app.route('/search')
def search():
    query = request.args.get('query', '').strip().lower()
    search_type = request.args.get('search_type', 'word')
    album_id = request.args.get('album', type=int)
    song_id = request.args.get('song', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = 100

    pos = request.args.get('pos')
    tense = request.args.get('tense')
    number = request.args.get('number')
    gender = request.args.get('gender')
    case = request.args.get('case')
    aspect = request.args.get('aspect')
    person = request.args.get('person')
    mood = request.args.get('mood')
    voice = request.args.get('voice')
    animacy = request.args.get('animacy')
    transitivity = request.args.get('transitivity')
    anaphoricity = request.args.get('anaphoricity')
    quality = request.args.get('quality')

    db = get_db()
    conditions = []
    params = []

    if query:
        if search_type == 'lemma':
            conditions.append("LOWER(t.lemma) LIKE ?")
        else:
            conditions.append("LOWER(t.word) LIKE ?")
        params.append(f'%{query}%')

    if pos:
        conditions.append('t.pos = ?')
        params.append(pos)
    if tense:
        conditions.append('t.tense = ?')
        params.append(tense)
    if number:
        conditions.append('t.number = ?')
        params.append(number)
    if gender:
        conditions.append('t.gender = ?')
        params.append(gender)
    if case:
        conditions.append('t."case" = ?')
        params.append(case)
    if aspect:
        conditions.append('t.aspect = ?')
        params.append(aspect)
    if person:
        conditions.append('t.person = ?')
        params.append(person)
    if mood:
        conditions.append('t.mood = ?')
        params.append(mood)
    if voice:
        conditions.append('t.voice = ?')
        params.append(voice)
    if animacy:
        conditions.append('t.animacy = ?')
        params.append(animacy)
    if transitivity:
        conditions.append('t.transitivity = ?')
        params.append(transitivity)
    if anaphoricity:
        conditions.append('t.anaphoricity = ?')
        params.append(anaphoricity)
    if quality:
        conditions.append('t.quality = ?')
        params.append(quality)

    if album_id:
        conditions.append("s.album_id = ?")
        params.append(album_id)
    if song_id:
        conditions.append("t.song_id = ?")
        params.append(song_id)

    if conditions:
        count_sql = f'''
            SELECT COUNT(*)
            FROM tokens t
            JOIN songs s ON t.song_id = s.id
            JOIN albums a ON s.album_id = a.id
            WHERE {' AND '.join(conditions)}
        '''
        total_results = db.execute(count_sql, params).fetchone()[0]
    else:
        count_sql = 'SELECT COUNT(*) FROM tokens'
        total_results = db.execute(count_sql).fetchone()[0]

    total_pages = math.ceil(total_results / per_page)
    if page < 1:
        page = 1
    elif page > total_pages and total_pages > 0:
        page = total_pages

    offset = (page - 1) * per_page

    if conditions:
        data_sql = f'''
            SELECT t.word, t.lemma, t.context,
                   t.pos, t.tense, t.number, t.gender, t."case",
                   t.aspect, t.person, t.mood, t.voice,
                   t.animacy, t.transitivity, t.anaphoricity, t.quality,
                   s.title, s.id AS song_id, s.artist, a.name AS album_name
            FROM tokens t
            JOIN songs s ON t.song_id = s.id
            JOIN albums a ON s.album_id = a.id
            WHERE {' AND '.join(conditions)}
            ORDER BY s.title, t.position
            LIMIT ? OFFSET ?
        '''
        cur = db.execute(data_sql, params + [per_page, offset])
    else:
        data_sql = '''
            SELECT t.word, t.lemma, t.context,
                   t.pos, t.tense, t.number, t.gender, t."case",
                   t.aspect, t.person, t.mood, t.voice,
                   t.animacy, t.transitivity, t.anaphoricity, t.quality,
                   s.title, s.id AS song_id, s.artist, a.name AS album_name
            FROM tokens t
            JOIN songs s ON t.song_id = s.id
            JOIN albums a ON s.album_id = a.id
            ORDER BY s.title, t.position
            LIMIT ? OFFSET ?
        '''
        cur = db.execute(data_sql, [per_page, offset])

    results = []
    for row in cur.fetchall():
        tags = _build_tags(row)
        context_text = row['context'] or 'Контекст не найден'
        word = row['word']
        highlighted_context = re.sub(
            r'\b(' + re.escape(word) + r')\b',
            r'<strong>\1</strong>',
            context_text,
            flags=re.IGNORECASE
        )
        results.append({
            'word': word,
            'lemma': row['lemma'],
            'artist': row['artist'],
            'title': row['title'],
            'album': row['album_name'],
            'song_id': row['song_id'],
            'tags': tags,
            'context': highlighted_context
        })

    pagination_params = request.args.copy()
    pagination_params.pop('page', None)

    return render_template('concordance.html',
                           query=query,
                           results=results,
                           page=page,
                           total_pages=total_pages,
                           total_results=total_results,
                           pagination_params=pagination_params)


def _build_tags(row):
    tags = []
    if row['pos']:
        tags.append(f"Часть речи: {TAG_LABELS.get(row['pos'], row['pos'])}")
    if row['tense']:
        tags.append(f"Время: {TAG_LABELS.get(row['tense'], row['tense'])}")
    if row['number']:
        tags.append(f"Число: {TAG_LABELS.get(row['number'], row['number'])}")
    if row['gender']:
        tags.append(f"Род: {TAG_LABELS.get(row['gender'], row['gender'])}")
    if row['case']:
        tags.append(f"Падеж: {TAG_LABELS.get(row['case'], row['case'])}")
    if row['aspect']:
        tags.append(f"Вид: {TAG_LABELS.get(row['aspect'], row['aspect'])}")
    if row['person']:
        tags.append(f"Лицо: {TAG_LABELS.get(row['person'], row['person'])}")
    if row['mood']:
        tags.append(f"Наклонение: {TAG_LABELS.get(row['mood'], row['mood'])}")
    if row['voice']:
        tags.append(f"Залог: {TAG_LABELS.get(row['voice'], row['voice'])}")
    if row['animacy']:
        tags.append(f"Одушевлённость: {TAG_LABELS.get(row['animacy'], row['animacy'])}")
    if row['transitivity']:
        tags.append(f"Переходность: {TAG_LABELS.get(row['transitivity'], row['transitivity'])}")
    if row['anaphoricity']:
        tags.append(f"Анафоричность: {TAG_LABELS.get(row['anaphoricity'], row['anaphoricity'])}")
    if row['quality']:
        tags.append(f"Качественность: {TAG_LABELS.get(row['quality'], row['quality'])}")
    return tags


@app.route('/song/<int:song_id>')
def song(song_id):
    db = get_db()
    song_data = db.execute('SELECT * FROM songs WHERE id = ?', (song_id,)).fetchone()
    if song_data is None:
        return "Песня не найдена", 404
    has_tokens = db.execute('SELECT COUNT(*) FROM tokens WHERE song_id = ?', (song_id,)).fetchone()[0] > 0
    return render_template('song.html', song=song_data, has_tokens=has_tokens)

@app.route('/album/<int:album_id>')
def view_album(album_id):
    db = get_db()
    album = db.execute('SELECT * FROM albums WHERE id = ?', (album_id,)).fetchone()
    if not album:
        return "Альбом не найден", 404
    songs = db.execute('''
        SELECT * FROM songs
        WHERE album_id = ? AND id IN (SELECT DISTINCT song_id FROM tokens)
        ORDER BY title
    ''', (album_id,)).fetchall()
    return render_template('album.html', album=album, songs=songs)

@app.route('/frequency')
def frequency():
    db = get_db()
    cur = db.execute('''
        SELECT lemma, COUNT(*) as cnt
        FROM tokens
        WHERE lemma != ''
        GROUP BY lemma
        ORDER BY cnt DESC
        LIMIT 100
    ''')
    frequencies = cur.fetchall()
    return render_template('frequency.html', frequencies=frequencies)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/history')
def history():
    db = get_db()
    sections = db.execute('SELECT * FROM history ORDER BY id').fetchall()
    return render_template('history.html', sections=sections)

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

if __name__ == '__main__':
    app.run(debug=True)