# FastAPI и Redis

## Windows

1. Распакуйте весь архив.
2. Установите Python 3.10 или новее. Для автоматического запуска Redis нужен работающий Docker Desktop или доступный `redis-server.exe`. Если Redis уже запущен на `127.0.0.1:6379` без пароля, ничего дополнительно запускать не нужно.
3. Откройте `START.bat` в папке `FASTAPI17.12`. При первом запуске скрипт установит Python-зависимости. Docker при необходимости скачает образ Redis.
4. После запуска откроется http://127.0.0.1:11000/ . Оставьте окно открытым.

Если Redis недоступен, проверьте сообщения в окне. При использовании Docker запустите Docker Desktop и повторите запуск. Инструкция Redis для Windows находится на https://redis.io/docs/latest/operate/oss_and_stack/install/install-redis/install-redis-on-windows/ .

## Ручной запуск

Запустите Redis на `127.0.0.1:6379`. В папке `fastApi-main` выполните

```bash
python -m pip install -r requirements.txt
python start.py
```

Можно запустить только FastAPI командой `python -m uvicorn main:app --host 127.0.0.1 --port 11000`.

Главная страница увеличивает счётчик при каждом открытии или обновлении. `GET /visits` возвращает значение без увеличения. Документация API находится по адресу http://127.0.0.1:11000/docs .
