import os
import secrets

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    # Сохраняем ключ между запусками, иначе пользователя разлогинит.
    key_file = os.path.join(app.instance_path, 'secret_key.txt')
    if not os.path.exists(key_file):
        with open(key_file, 'w', encoding='utf-8') as file:
            file.write(secrets.token_hex(32))
    with open(key_file, encoding='utf-8') as file:
        secret_key = file.read().strip()

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        DATABASE=os.path.join(app.instance_path, 'flaskr.sqlite'),
    )
    if test_config is None:
        app.config.from_pyfile('config.py', silent=True)
    else:
        app.config.update(test_config)

    from . import db
    db.init_app(app)

    from . import auth
    app.register_blueprint(auth.bp)

    from . import blog
    app.register_blueprint(blog.bp)
    app.add_url_rule('/', endpoint='index')

    # Новая база создаётся автоматически; старую не стираем.
    with app.app_context():
        db.init_db()
        db.migrate_db()

    return app
