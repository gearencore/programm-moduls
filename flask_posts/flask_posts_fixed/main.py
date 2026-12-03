"""Запуск веб-приложения про посты."""
from flaskr import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
