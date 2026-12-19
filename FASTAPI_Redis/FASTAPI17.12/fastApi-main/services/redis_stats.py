import redis
from redis.backoff import NoBackoff
from redis.retry import Retry

VISITS_KEY = "server:visits_count"

r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=0,
    protocol=2,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
    retry=Retry(NoBackoff(), 0),
)


def increment_visit():
    return r.incr(VISITS_KEY)


def get_visits():
    count = r.get(VISITS_KEY)
    return int(count) if count is not None else 0
