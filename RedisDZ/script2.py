from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import redis
from redis.exceptions import RedisError

app = FastAPI()

r = redis.Redis(host="127.0.0.1", port=6379, db=0)

@app.get("/", response_class=HTMLResponse)
def home():
    try:
        r.ping()
        return "<h1>Redis подключён</h1>"
    except RedisError:
        return "<h1>Redis недоступен</h1>"
