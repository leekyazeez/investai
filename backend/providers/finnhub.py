from decimal import Decimal
import math, time
from datetime import datetime, timezone
import httpx
from .. import config
from ..cache import cached, singleflight
from ..errors import fail, upstream, malformed


def finnhub_request(endpoint, params):
    if not config.FINNHUB_API_KEY:
        fail(503, "configuration", "Finnhub is not configured.")
    try:
        r = httpx.get(
            "https://finnhub.io/api/v1/" + endpoint,
            params=params,
            headers={"X-Finnhub-Token": config.FINNHUB_API_KEY},
            timeout=10,
        )
        if not r.is_success:
            upstream("Finnhub", r.status_code)
        data = r.json()
    except httpx.TimeoutException:
        upstream("Finnhub", 504)
    except httpx.HTTPError:
        upstream("Finnhub", 502)
    except ValueError:
        malformed()
    if not isinstance(data, dict) or data.get("error"):
        malformed()
    return data


def number(x):
    if type(x) in (float, int) and abs(x) < 1e100 and math.isfinite(x):
        return round(x, 2)


def timestamp(t):
    if number(t) is not None and t > 0:
        try:
            return datetime.fromtimestamp(t, timezone.utc).isoformat()
        except (ValueError, OverflowError, OSError):
            pass


def quote(symbol):
    q = finnhub_request("quote", {"symbol": symbol})
    if not q or (type(q.get("c")) in (float, int) and q["c"] == 0):
        fail(404, "unknown_ticker", "No quote found for that ticker.")
    price = number(q.get("c"))
    if price is None or price <= 0:
        malformed()
    return dict(
        price=price,
        change=number(q.get("d")),
        change_percent=number(q.get("dp")),
        quote_at=timestamp(q.get("t")),
    )


def fundamentals(symbol):
    p = finnhub_request("stock/profile2", {"symbol": symbol})
    m = finnhub_request("stock/metric", {"symbol": symbol, "metric": "all"}).get(
        "metric"
    )
    if m is None:
        m = {}
    if not isinstance(m, dict):
        malformed()
    beta = number(m.get("beta"))
    cap = p.get("marketCapitalization")
    # Finnhub profile2 uses millions. Scale before any display rounding.
    if number(cap) is not None:
        amount = Decimal(str(cap)) * 1_000_000
        cap = int(amount) if amount == int(amount) else float(amount)
    else:
        cap = None
    return dict(
        company=(
            p.get("name") if isinstance(p.get("name"), str) and p["name"] else symbol
        ),
        currency=p.get("currency") if isinstance(p.get("currency"), str) else None,
        industry=(
            p.get("finnhubIndustry")
            if isinstance(p.get("finnhubIndustry"), str)
            else None
        ),
        market_cap=cap,
        gross_margin_ttm=number(m.get("grossMarginTTM")),
        net_margin_ttm=number(m.get("netProfitMarginTTM")),
        debt_to_equity=number(m.get("totalDebt/totalEquityQuarterly")),
        roe_ttm=number(m.get("roeTTM")),
        pe=number(m.get("peTTM")),
        eps=number(m.get("epsTTM")),
        revenue_growth=number(m.get("revenueGrowthTTMYoy")),
        beta=beta,
        risk=(
            None
            if beta is None
            else (
                "High"
                if abs(beta) >= 1.5
                else "Moderate" if abs(beta) >= 1 else "Lower"
            )
        ),
        week_52_high=number(m.get("52WeekHigh")),
        week_52_low=number(m.get("52WeekLow")),
    )


def stock(symbol):
    return singleflight(("stock", symbol), lambda: _stock(symbol))


def _stock(symbol):
    q = cached(symbol, "quote", 60, quote)
    f = cached(symbol, "fundamentals", 3600, fundamentals)
    return dict(
        symbol=symbol,
        **q,
        **f,
        snapshot=q["quote_fetched_at"] + "/" + f["fundamentals_fetched_at"],
    )


def history(symbol, days):
    return singleflight(("chart", symbol, days), lambda: _history(symbol, days))


def _history(symbol, days):
    if not 5 <= days <= 365:
        fail(400, "validation", "Choose 5 to 365 trading days.")
    end = int(time.time())
    data = finnhub_request(
        "stock/candle",
        {
            "symbol": symbol,
            "resolution": "D",
            "from": end - 2 * days * 86400,
            "to": end,
        },
    )
    if data.get("s") == "no_data":
        fail(404, "no_history", "No history available for this period.")
    dates, prices = data.get("t"), data.get("c")
    if (
        data.get("s") != "ok"
        or not isinstance(dates, list)
        or not isinstance(prices, list)
        or len(dates) != len(prices)
    ):
        malformed()
    daily = {}
    for t, c in zip(dates, prices):
        date = timestamp(t)
        close = number(c)
        if date and close and close > 0:
            daily[date[:10]] = close
    if not daily:
        malformed()
    dates = sorted(daily)[-days:]
    change = (daily[dates[-1]] / daily[dates[0]] - 1) * 100
    return {
        "symbol": symbol,
        "period_change": f"{change:+.2f}%",
        "points": [dict(date=d, close=daily[d]) for d in dates],
    }
