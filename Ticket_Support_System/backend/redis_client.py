import redis

def get_redis():
    try:
        r = redis.Redis(
            host="localhost",
            port=6379,
            socket_connect_timeout=1,
            decode_responses=True
        )
        r.ping()
        return r
    except Exception as e:
        print("Redis unavailable:", e)
        return None

redis_client = get_redis()
