"""Run from the repository root. No provider connections or secrets required."""

import sys, logging, json, time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pathlib import Path
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import main as m, cache, config
from backend.providers import finnhub, openai_client
from backend.schemas import Education
from backend.metrics import compact_cap
from datetime import datetime, timezone
from fastapi import HTTPException

note = {
    "summary": "Example operates in software, and its revenue grew {{revenue_growth_yoy}} over the previous year. Its beta of {{beta}} suggests the shares have tended to move more than the market.",
    "strengths": [
        {
            "title": "Growing sales",
            "explanation": "Revenue grew {{revenue_growth_yoy}} over the past 12 months. That gives the business more sales to cover expenses. Check whether costs rose faster before assuming profits improved.",
            "citations": ["revenue_growth_yoy"],
        }
    ],
    "risks": [
        {
            "title": "Market sensitivity",
            "explanation": "Beta was {{beta}}, above the market benchmark of 1.0. This suggests the shares tended to move more than the market. Past sensitivity can change as the business evolves.",
            "citations": ["beta"],
        }
    ],
    "questions": [
        "What drove the change in sales in the latest 10-K?",
        "How did expenses change over the same period?",
    ],
}

config.FINNHUB_API_KEY = config.OPENAI_API_KEY = "fixture"
config.OPENAI_MODEL = "mock-model"
config.CACHE_MAX_SYMBOLS = 500
config.MAX_DAILY_AI_CALLS = 100
config.TRUST_PROXY_HEADERS = False
logging.disable(logging.WARNING)
calls = []
error = None
n = 40


def transport(self, r):
    path = r.url.path
    ai = path.endswith("/responses")
    assert r.extensions["timeout"]["read"] == (30 if ai else 10)
    assert "fixture" not in str(r.url)
    calls.append(path)
    if error and error[0] == ai:
        _, status, code = error
        if status == 504:
            raise httpx.ReadTimeout("sensitive")
        return httpx.Response(
            status, json={"error": {"message": "sensitive", "code": code}}
        )
    if ai:
        assert b'"strict":true' in r.content.replace(b" ", b"")
        body = json.loads(r.content)
        assert body["model"] == config.OPENAI_MODEL and body["store"] is False
        payload = json.loads(body["input"])
        assert all(
            {"value", "unit", "as_of", "metric_id"} <= metric.keys()
            for metric in payload["metrics"]
        )
        assert any(item["value"] is None for item in payload["metrics"])
        data = {
            "id": "resp_fixture",
            "created_at": 1,
            "model": config.OPENAI_MODEL,
            "object": "response",
            "status": "completed",
            "output": [
                {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [
                        {
                            "type": "output_text",
                            "annotations": [],
                            "text": json.dumps(note),
                        }
                    ],
                }
            ],
        }
    else:
        assert r.headers["X-Finnhub-Token"] == "fixture"
        symbol = r.url.params["symbol"]
        if path.endswith("quote"):
            data = {"c": 0 if symbol == "UNKNOWN" else 100, "t": 1704067200}
        elif path.endswith("profile2"):
            data = {
                "name": "Example",
                "currency": "USD",
                "finnhubIndustry": "Software",
                "marketCapitalization": 2500,
            }
        elif path.endswith("metric"):
            data = {
                "metric": (
                    None
                    if symbol == "BF-B"
                    else {
                        "beta": 1.6,
                        "peTTM": 20,
                        "epsTTM": 5,
                        "revenueGrowthTTMYoy": 4,
                        "grossMarginTTM": 57.25,
                        "netProfitMarginTTM": 14.8,
                        "totalDebt/totalEquityQuarterly": 0.65,
                        "roeTTM": 18.2,
                    }
                )
            }
        else:
            assert path.endswith("candle")
            assert int(r.url.params["to"]) - int(r.url.params["from"]) == 60 * 86400
            data = (
                {
                    "s": "ok",
                    "t": [1704067200 + i * 86400 for i in reversed(range(n))],
                    "c": list(reversed(range(1, n + 1))),
                }
                if n
                else {"s": "no_data"}
            )
    return httpx.Response(200, json=data)


count = 0


def check(label, result):
    global count
    assert result, label
    count += 1
    print("PASS", label)


def failure(resp, status, code):
    return (
        resp.status_code == status
        and "sensitive" not in resp.text
        and resp.json()["detail"]["code"] == code
    )


with patch.object(httpx.HTTPTransport, "handle_request", transport):
    c = TestClient(m.app)

    def stock(s="AAPL"):
        return c.get("/api/stocks/" + s)

    def ai(**args):
        return c.post("/api/analyze", json={"symbol": "AAPL", **args})

    check(
        "health and root",
        c.get("/health").status_code == 200
        and c.get("/").json()["market_data"] == "Finnhub",
    )
    for host in ["localhost", "127.0.0.1"]:
        origin = "http://" + host + ":5173"
        check(
            "CORS " + host,
            c.options(
                "/api/analyze",
                headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
            ).headers["access-control-allow-origin"]
            == origin,
        )
    a = stock(" aapl ").json()
    check(
        "normalized snapshot",
        a["symbol"] == "AAPL"
        and a["price"] == 100
        and a["quote_at"].startswith("2024-01-01"),
    )
    check(
        "metrics and units",
        a["market_cap"] == 2500000000
        and a["risk"] == "High"
        and a["revenue_growth"] == 4
        and a["eps"] == 5
        and a["change"] is None,
    )
    hist = "/api/history/AAPL"
    points = c.get(hist).json()["points"]
    check(
        "four requests, 60 calendar days, last 30 sessions",
        len(calls) == 4
        and len(points) == 30
        and points[0]["close"] == 11
        and points[-1]["close"] == 40,
    )
    example = ai(snapshot=a["snapshot"]).json()
    check(
        "data completeness",
        example["data_completeness"]
        == dict(
            available_count=10,
            total_count=14,
            quote=dict(
                available_count=1,
                total_count=3,
                missing_fields=["change", "change_percent"],
            ),
            fundamentals=dict(
                available_count=9,
                total_count=11,
                missing_fields=["high_52w", "low_52w"],
            ),
            missing_fields=["change", "change_percent", "high_52w", "low_52w"],
        ),
    )
    check(
        "verified metric display",
        example["metrics"] == a["metrics"]
        and "4%" in example["strengths"][0]["explanation"],
    )
    items = {m["metric_id"]: m for m in example["metrics"]}
    check(
        "compact cap and exact value",
        items["market_cap"]["display"] == "$2.5B"
        and items["market_cap"]["value"] == 2500000000
        and compact_cap(850000000, "USD") == "$850M"
        and compact_cap(3500000000000, "USD") == "$3.5T"
        and compact_cap(2500000000, "EUR") == "EUR 2.5B",
    )
    with patch.object(
        finnhub,
        "finnhub_request",
        side_effect=[{"marketCapitalization": 2500.123456}, {}],
    ):
        check(
            "preserve fractional millions",
            finnhub.fundamentals("TEST")["market_cap"] == 2500123456,
        )
    check(
        "distinct daily labels",
        [items[k]["name"] for k in ("change", "change_percent")]
        == ["Daily change ($)", "Daily change (%)"],
    )
    new_fields = {
        "gross_margin_ttm": (57.25, "%"),
        "net_margin_ttm": (14.8, "%"),
        "debt_to_equity": (0.65, "×"),
        "roe_ttm": (18.2, "%"),
    }
    check(
        "four fundamentals and units",
        all(
            (items[k]["value"], items[k]["unit"]) == v
            and items[k]["time_source"] == "retrieved"
            for k, v in new_fields.items()
        ),
    )
    if "--example" in sys.argv:
        (Path(__file__).parent / "mock_analysis.json").write_text(
            json.dumps(example, indent=2, ensure_ascii=False) + "\n"
        )
    check(
        "SDK structured output and cache reuse",
        "1.6" in example["summary"] and len(calls) == 5,
    )
    with patch.object(cache, "time", wraps=cache.time) as clock:
        clock.monotonic.return_value = cache.cache["AAPL"]["quote"][0] + 1
        stock()
        check("quote expires first", len(calls) == 6)
    check("stale snapshot", failure(ai(snapshot=a["snapshot"]), 409, "stale"))
    cache.reset_cache()
    stock()
    check("cache reset", len(calls) == 9)
    check(
        "dots and hyphens, nullable metrics",
        stock("brk.b").status_code == 200 and stock("BF-B").json()["beta"] is None,
    )
    check(
        "new fundamentals nullable",
        all(
            x["value"] is None and x["display"] is None
            for x in stock("BF-B").json()["metrics"]
            if x["metric_id"] in new_fields
        ),
    )
    check("unknown ticker", failure(stock("UNKNOWN"), 404, "unknown_ticker"))
    check(
        "validation",
        all(
            failure(r, 422, "validation")
            for r in [
                stock("A!"),
                ai(symbol=".."),
                ai(goal="x" * 121),
                ai(risk_tolerance="x" * 41),
            ]
        ),
    )
    check("history bounds", failure(c.get(hist + "?days=1"), 400, "validation"))
    n = 2
    check(
        "short history UTC",
        c.get(hist).json()["points"]
        == [{"date": "2024-01-01", "close": 1}, {"date": "2024-01-02", "close": 2}],
    )
    n = 0
    check("no history", failure(c.get(hist), 404, "no_history"))
    for is_ai, status, provider_code, expected, code in [
        (False, 401, None, 502, "provider_auth"),
        (False, 403, None, 403, "access_denied"),
        (False, 429, None, 429, "provider_limit"),
        (False, 500, None, 502, "provider_error"),
        (False, 503, None, 503, "provider_error"),
        (False, 504, None, 504, "timeout"),
        (True, 429, "insufficient_quota", 429, "quota"),
        (True, 404, "model_not_found", 502, "model"),
        (True, 504, None, 504, "timeout"),
    ]:
        error = (is_ai, status, provider_code)
        cache.reset_limits()
        before = len(calls)
        r = ai() if is_ai else stock("MSFT")
        check(
            ("AI " if is_ai else "Finnhub ") + code + " " + str(status),
            failure(r, expected, code) and len(calls) == before + 1,
        )
    error = None
    check("errors never cached", stock("MSFT").status_code == 200)
    cache.reset_limits()
    check(
        "IP limit",
        all(ai().status_code == 200 for _ in range(5))
        and failure(ai(), 429, "rate_limit"),
    )
    cache.limit("different")
    cache.reset_limits()
    check("reset", ai().status_code == 200)
    with patch.object(finnhub, "finnhub_request", return_value={"c": "bad"}):
        check("malformed quote", failure(stock("BAD"), 502, "invalid_data"))
    with patch.object(
        finnhub, "finnhub_request", return_value={"s": "ok", "c": [10], "t": []}
    ):
        check("mismatched candles", failure(c.get(hist), 502, "invalid_data"))
    with patch.object(openai_client, "generate", return_value=None):
        check("unparsed AI response", failure(ai(), 502, "invalid_data"))

    with patch.object(config, "OPENAI_API_KEY", None):
        check("missing AI configuration", failure(ai(), 503, "configuration"))
    for key in ("invented", "high_52w"):
        cache.reset_limits()
        with patch.dict(note["strengths"][0], citations=[key]):
            check("reject citation " + key, failure(ai(), 502, "ungrounded_analysis"))
    cache.reset_limits()
    check(
        "reject missing fundamentals",
        failure(ai(symbol="BF-B"), 502, "ungrounded_analysis"),
    )
    cache.reset_limits()
    with patch.dict(note["risks"][0], explanation="The share reached an annual high."):
        check(
            "reject unavailable metric in prose",
            failure(ai(), 502, "ungrounded_analysis"),
        )
    for phrase in [
        "strong buy",
        "buy rating",
        "sell now",
        "guaranteed return",
        "price target of",
        "you should buy",
        "You SHOULD Sell",
    ]:
        cache.reset_limits()
        with patch.dict(note, questions=[phrase, "What changed?"]):
            check("reject " + phrase, failure(ai(), 502, "ungrounded_analysis"))
    for text in ["Return of 99%", "{{high_52w}}", "{{price}}"]:
        cache.reset_limits()
        with patch.dict(note["risks"][0], explanation=text):
            check(
                "reject unsupported figure " + text,
                failure(ai(), 502, "ungrounded_analysis"),
            )
    for field, invalid in [
        ("strengths", []),
        ("risks", note["risks"] * 4),
        ("questions", ["Only one?"]),
    ]:
        cache.reset_limits()
        with patch.dict(note, {field: invalid}):
            check("schema bounds " + field, failure(ai(), 502, "invalid_data"))

    cache.reset_cache()
    gate = Barrier(8)
    original = finnhub.finnhub_request

    def delayed(endpoint, params):
        time.sleep(0.03)
        return original(endpoint, params)

    def simultaneous(i):
        gate.wait(timeout=10)
        return stock("msft" if i % 2 else "MSFT").json()["snapshot"]

    before = len(calls)
    with patch.object(finnhub, "finnhub_request", delayed), ThreadPoolExecutor(
        max_workers=8
    ) as pool:
        snapshots = list(pool.map(simultaneous, range(8)))
    check(
        "concurrent cold lookup deduplicated",
        len(set(snapshots)) == 1 and len(calls) == before + 3,
    )

    def via(addr):
        return c.post(
            "/api/analyze",
            headers={"X-Forwarded-For": addr + ", 192.0.2.10"},
            json={"symbol": "MSFT"},
        )

    with patch.object(
        openai_client, "generate", return_value=Education.model_validate(note)
    ):
        for trust in (False, True):
            cache.reset_limits()
            with patch.object(config, "TRUST_PROXY_HEADERS", trust):
                assert all(via("192.0.2.1").status_code == 200 for _ in range(5))
                check(
                    "proxy trust " + str(trust),
                    via("192.0.2.1").status_code == 429
                    and via("192.0.2.2").status_code == (200 if trust else 429),
                )
    for phrase in [
        "Beta of 1.0 is a market benchmark.",
        "A beta of 1.0 tracks the benchmark.",
        "Compare the 52-week range in the 10-K and 10-Q with the S&P 500 over 12 months.",
        "Compare against a threshold of 0%, above 0 and below 1.",
    ]:
        cache.reset_limits()
        with patch.dict(note["risks"][0], explanation=phrase):
            check("educational terms " + phrase, ai().status_code == 200)
    for phrase in [
        "Beta is 1.0.",
        "The company has a beta of 1.0.",
        "Its 52-week high was reached.",
        "Revenue grew 0%.",
        "A beta of 1.05",
        "{{...}}",
        "{{invented}}",
        "Above 100",
        "Profit was 1 billion.",
    ]:
        cache.reset_limits()
        with patch.dict(note["risks"][0], explanation=phrase):
            check(
                "block raw figure or placeholder " + phrase,
                failure(ai(), 502, "ungrounded_analysis"),
            )
    cache.reset_limits()
    with patch.dict(
        note["risks"][0], title="Missing data", explanation="high_52w", citations=[]
    ):
        check(
            "verified missing category",
            "52-week high is unavailable" in ai().json()["risks"][0]["explanation"],
        )
    with patch.dict(
        note["risks"][0], title="Missing data", explanation="beta", citations=[]
    ):
        check("no false missing category", failure(ai(), 502, "ungrounded_analysis"))
    with patch.dict(note["risks"][0], citations=[]):
        check("no uncited assertion", failure(ai(), 502, "ungrounded_analysis"))
    cache.reset_cache()
    with patch.object(config, "CACHE_MAX_SYMBOLS", 2):
        for symbol in ("AAPL", "MSFT", "AAPL", "IBM"):
            stock(symbol)
        check(
            "LRU evicts whole symbol",
            list(cache.cache) == ["AAPL", "IBM"]
            and all(
                set(bucket) == {"quote", "fundamentals"}
                for bucket in cache.cache.values()
            ),
        )
    cache.reset_limits()
    with patch.object(cache, "MAX_IPS", 2), patch.object(cache, "time") as clock:
        clock.monotonic.return_value = 100
        cache.limit("a")
        cache.limit("b")
        try:
            cache.limit("c")
            raise AssertionError("IP capacity exceeded")
        except HTTPException as exc:
            check(
                "bounded IP tracking", exc.status_code == 429 and len(cache.limits) == 2
            )
        clock.monotonic.return_value = 161
        cache.limit("c")
        check("expired buckets pruned", list(cache.limits) == ["c"])
    cache.reset_limits()
    cache.reset_daily_calls()
    with patch.object(config, "MAX_DAILY_AI_CALLS", 1), patch.object(
        config, "TRUST_PROXY_HEADERS", True
    ):
        assert ai(snapshot="stale").status_code == 409
        assert via("192.0.2.1").status_code == 200
        before = len(calls)
        check(
            "daily limit shared across IPs, no outbound call",
            failure(via("192.0.2.2"), 429, "daily_ai_limit") and len(calls) == before,
        )
        with patch.object(cache, "datetime", wraps=datetime) as day:
            day.now.return_value = datetime(2099, 1, 1, tzinfo=timezone.utc)
            check("UTC rollover", via("192.0.2.2").status_code == 200)
        cache.reset_daily_calls()
        check("reset daily limit", via("192.0.2.3").status_code == 200)
        cache.reset_daily_calls()
        with patch.object(openai_client, "generate", return_value=None):
            assert via("192.0.2.4").status_code == 502
        check(
            "provider failure counts toward cap",
            failure(via("192.0.2.5"), 429, "daily_ai_limit"),
        )
    cache.reset_daily_calls()

    def reserve(i):
        try:
            cache.reserve_ai_call()
            return True
        except HTTPException as exc:
            assert exc.status_code == 429
            return False

    with patch.object(config, "MAX_DAILY_AI_CALLS", 3), ThreadPoolExecutor(
        max_workers=8
    ) as pool:
        check("atomic budget under contention", sum(pool.map(reserve, range(24))) == 3)
    cache.reset_daily_calls()
    with patch.object(config, "MAX_DAILY_AI_CALLS", 0):
        check("zero daily budget disables AI", not reserve(0))
    print(f"{count}/{count} mocked checks passed")
