import sqlite3
from datetime import datetime

import click
from flask import current_app, g


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource('schema.sql') as f:
        db.executescript(f.read().decode('utf-8'))
    db.commit()


def migrate_db():
    db = get_db()
    columns = {row['name'] for row in db.execute('PRAGMA table_info(post)')}
    if 'tags' not in columns:
        db.execute("ALTER TABLE post ADD COLUMN tags TEXT NOT NULL DEFAULT ''")
    db.execute("""CREATE TABLE IF NOT EXISTS likes (
        post_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        PRIMARY KEY (post_id, user_id),
        FOREIGN KEY (post_id) REFERENCES post (id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
    )""")
    db.commit()


@click.command('init-db')
def init_db_command():
    """Создать отсутствующие таблицы, не удаляя данные."""
    init_db()
    migrate_db()
    click.echo('База данных готова.')


@click.command('migrate-db')
def migrate_db_command():
    """Добавить недостающие столбцы и таблицы."""
    migrate_db()
    click.echo('Обновление базы данных завершено.')


def parse_timestamp(value):
    return datetime.fromisoformat(value.decode('utf-8'))


sqlite3.register_converter('timestamp', parse_timestamp)


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(migrate_db_command)
