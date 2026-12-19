import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

from redis.exceptions import RedisError
from services.redis_stats import r

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:11000"


def redis_ready():
    try:
        return bool(r.ping())
    except RedisError:
        return False


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def find_redis():
    found = shutil.which("redis-server")
    if found:
        return found
    if os.name == "nt":
        for folder in (ROOT, Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Redis"):
            candidate = folder / "redis-server.exe"
            if candidate.is_file():
                return str(candidate)
    return None


def wait_for_redis(process=None):
    for _ in range(50):
        if redis_ready():
            return True
        if process and process.poll() is not None:
            break
        time.sleep(0.2)
    return False


def start_redis():
    if redis_ready():
        print("Redis уже работает на 127.0.0.1:6379.")
        return None, None
    if port_open(6379):
        print("Порт 6379 занят, но Redis не отвечает без пароля. Проверьте службу Redis.")
        return None, None

    executable = find_redis()
    if executable:
        data = ROOT / ".redis-data"
        data.mkdir(exist_ok=True)
        try:
            with (data / "redis-start.log").open("a", encoding="utf-8") as log:
                process = subprocess.Popen(
                    [executable, "--bind", "127.0.0.1", "--port", "6379",
                     "--dir", str(data), "--appendonly", "yes"],
                    stdout=log, stderr=subprocess.STDOUT, cwd=ROOT,
                )
            if wait_for_redis(process):
                print("Redis запущен.")
                return process, None
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
            print("Redis не запустился. Проверьте .redis-data/redis-start.log.")
        except (OSError, subprocess.SubprocessError) as error:
            print("Не удалось запустить Redis:", error)
        return None, None

    if shutil.which("docker"):
        print("Запускаю Redis через Docker. При первом запуске образ будет скачан.")
        try:
            result = subprocess.run(
                ["docker", "run", "-d", "--rm", "-p", "127.0.0.1:6379:6379",
                 "-v", "fastapi_redis_visits_data:/data", "redis:7-alpine",
                 "redis-server", "--bind", "0.0.0.0", "--appendonly", "yes"],
                capture_output=True, text=True, timeout=180, check=True,
            )
            container = result.stdout.strip()
            if wait_for_redis():
                print("Redis запущен в Docker.")
                return None, container
            subprocess.run(["docker", "stop", container], capture_output=True, timeout=15)
            print("Redis в Docker не ответил на порту 6379.")
        except (OSError, subprocess.SubprocessError) as error:
            print("Не удалось запустить Docker:", getattr(error, "stderr", None) or error)

    print("Redis недоступен. Запустите Redis на 127.0.0.1:6379 или включите Docker Desktop.")
    return None, None


def wait_for_app(process):
    for _ in range(100):
        if process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(URL + "/health", timeout=0.5) as response:
                if response.status == 200 and b"fastapi-redis-visits" in response.read():
                    return True
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.2)
    return False


def stop_process(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if port_open(11000):
        print("Порт 11000 уже занят. Закройте предыдущий запуск приложения.")
        return 1

    redis_process = app_process = container = None
    try:
        redis_process, container = start_redis()
        app_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "11000"],
            cwd=ROOT,
        )
        if not wait_for_app(app_process):
            print("FastAPI не запустился. Проверьте сообщение выше.")
            return 1
        print("Откройте", URL)
        if not args.no_browser:
            webbrowser.open(URL)
        return app_process.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        stop_process(app_process)
        stop_process(redis_process)
        if container:
            try:
                subprocess.run(["docker", "stop", container], capture_output=True, timeout=20)
            except (OSError, subprocess.SubprocessError):
                print("Не удалось остановить контейнер Docker", container)


if __name__ == "__main__":
    sys.exit(main())
