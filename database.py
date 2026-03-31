import sqlite3
import os
import hashlib
import config

DB_FILE = config.FULL_DB_PATH


def get_connection():
    return sqlite3.connect(DB_FILE, check_same_thread=False)


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS news_table (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            news_hash TEXT UNIQUE,
            source TEXT,
            publish_time INTEGER,
            title TEXT,
            content TEXT,
            url TEXT,
            ai_sentiment TEXT,
            ai_reason TEXT,
            related_stocks TEXT
        )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_publish_time ON news_table(publish_time DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_source ON news_table(source)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sentiment ON news_table(ai_sentiment)')
    conn.commit()
    conn.close()


def generate_hash(content):
    return hashlib.md5(content.encode('utf-8')).hexdigest()


def insert_news(news_list):
    if not news_list:
        return 0

    conn = get_connection()
    cursor = conn.cursor()
    inserted_count = 0

    # Start explicit transaction for speed
    cursor.execute("BEGIN TRANSACTION")
    try:
        for item in news_list:
            hash_text = item.get('content') or item.get('title') or str(item.get('publish_time'))
            news_hash = generate_hash(hash_text)

            try:
                cursor.execute('''
                    INSERT INTO news_table (news_hash, source, publish_time, title, content, url)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    news_hash,
                    item['source'],
                    item['publish_time'],
                    item['title'],
                    item['content'],
                    item.get('url', '')
                ))
                inserted_count += 1
            except sqlite3.IntegrityError:
                pass
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"[DB] Insert failed: {e}")
        inserted_count = 0
    finally:
        conn.close()
    return inserted_count


def get_unprocessed_news(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, title, content FROM news_table
        WHERE ai_sentiment IS NULL
        ORDER BY publish_time DESC LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{'id': r[0], 'title': r[1], 'content': r[2]} for r in rows]


def update_news_ai_result(news_id, sentiment, reason, stocks):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE news_table
        SET ai_sentiment = ?, ai_reason = ?, related_stocks = ?
        WHERE id = ?
    ''', (sentiment, reason, stocks, news_id))
    conn.commit()
    conn.close()


def get_latest_news(limit=200):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, source, publish_time, title, content, ai_sentiment, ai_reason, related_stocks, url
        FROM news_table
        ORDER BY publish_time DESC LIMIT ?
    ''', (limit,))

    columns = [col[0] for col in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return [dict(zip(columns, row)) for row in rows]


def get_stats():
    """Return summary statistics for the dashboard."""
    conn = get_connection()
    cursor = conn.cursor()

    stats = {}

    cursor.execute('SELECT COUNT(*) FROM news_table')
    stats['total'] = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM news_table WHERE ai_sentiment IS NOT NULL')
    stats['ai_processed'] = cursor.fetchone()[0]

    stats['ai_pending'] = stats['total'] - stats['ai_processed']

    cursor.execute('SELECT source, COUNT(*) FROM news_table GROUP BY source')
    stats['by_source'] = dict(cursor.fetchall())

    cursor.execute('''
        SELECT ai_sentiment, COUNT(*) FROM news_table
        WHERE ai_sentiment IS NOT NULL
        GROUP BY ai_sentiment
    ''')
    stats['by_sentiment'] = dict(cursor.fetchall())

    # Recent 1 hour count
    import time
    one_hour_ago = int(time.time()) - 3600
    cursor.execute('SELECT COUNT(*) FROM news_table WHERE publish_time > ?', (one_hour_ago,))
    stats['last_hour'] = cursor.fetchone()[0]

    conn.close()
    return stats


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
    print("Stats:", get_stats())
