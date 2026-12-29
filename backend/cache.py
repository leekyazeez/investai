from collections import OrderedDict
import time
from concurrent.futures import Future
from datetime import datetime, timezone
from threading import Lock
from ipaddress import ip_address
from . import config
from .errors import fail

cache = OrderedDict()
limits = OrderedDict()
MAX_IPS = 2000
_daily_date = None
_daily_calls = 0
guard = Lock()


def reset_cache():
    with guard:
        cache.clear()


def reset_limits():
    with guard:
        limits.clear()


def reset_daily_calls():
    global _daily_date, _daily_calls
    with guard:
        _daily_date = None
        _daily_calls = 0


def reserve_ai_call():
    global _daily_date, _daily_calls
    with guard:
        today = datetime.now(timezone.utc).date()
        if today != _daily_date:
            _daily_date = today
            _daily_calls = 0
        if _daily_calls >= config.MAX_DAILY_AI_CALLS:
            fail(
                429,
                "daily_ai_limit",
                "Daily AI request limit reached. Try again after midnight UTC.",
            )
        _daily_calls += 1


def limit(ip):
    with guard:
        now = time.monotonic()
        # Buckets are ordered by last accepted request, so only inspect expired heads.
        while limits and next(iter(limits.values()))[-1] <= now - 60:
            limits.popitem(last=False)
        if ip not in limits and len(limits) >= MAX_IPS:
            fail(429, "rate_limit", "Request capacity reached. Try again in a minute.")
        hits = [t for t in limits.get(ip, []) if t > now - 60]
        if len(hits) >= 5:
            fail(429, "rate_limit", "Five analyses per minute allowed. Try later.")
        limits[ip] = hits + [now]
        limits.move_to_end(ip)


def cached(symbol, kind, ttl, fetch):
    with guard:
        entry = cache.get(symbol, {}).get(kind)
        if entry and entry[0] > time.monotonic():
            cache.move_to_end(symbol)
            return entry[1]
    value = fetch(symbol)
    value[kind + "_fetched_at"] = datetime.now(timezone.utc).isoformat()
    with guard:
        cache.setdefault(symbol, {})[kind] = (time.monotonic() + ttl, value)
        cache.move_to_end(symbol)
        while len(cache) > config.CACHE_MAX_SYMBOLS:
            cache.popitem(last=False)
    return value


def client_ip(request):
    if config.TRUST_PROXY_HEADERS:
        try:
            return str(
                ip_address(
                    request.headers.get("x-forwarded-for", "").split(",")[0].strip()
                )
            )
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


# Concurrent callers share the result (including failures) only while work is active.
_flights = {}


def singleflight(key, load):
    with guard:
        future = _flights.get(key)
        leader = future is None
        if leader:
            future = _flights[key] = Future()
    if not leader:
        return future.result()
    try:
        result = load()
        future.set_result(result)
        return result
    except BaseException as exc:
        future.set_exception(exc)
        raise
    finally:
        with guard:
            del _flights[key]
