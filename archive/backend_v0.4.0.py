from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import os, json, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone

load_dotenv()
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")

app = FastAPI(title="InvestAI API", version="0.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalysisRequest(BaseModel):
    symbol: str
    goal: str = "long-term investing"
    risk_tolerance: str = "moderate"

def finnhub_request(endpoint, params):
    if not FINNHUB_API_KEY:
        raise HTTPException(status_code=500, detail="FINNHUB_API_KEY is missing.")

    params["token"] = FINNHUB_API_KEY
    query = urllib.parse.urlencode(params)
    url = f"https://finnhub.io/api/v1/{endpoint}?{query}"

    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            return json.loads(response.read().decode())
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not connect to Finnhub: {exc}"
        )

def safe_round(value, digits=2):
    if value is None:
        return "—"
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return "—"

def format_market_cap(value):
    if value is None:
        return "—"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}T"
    if value >= 1_000:
        return f"{value / 1_000:.2f}B"
    return f"{value:.2f}M"

def calculate_risk(metrics):
    beta = metrics.get("beta")
    if beta is None:
        return "Unknown"
    if beta >= 1.5:
        return "High"
    if beta >= 1.0:
        return "Moderate"
    return "Lower"

def get_live_stock(symbol):
    symbol = symbol.strip().upper()

    quote = finnhub_request("quote", {"symbol": symbol})
    profile = finnhub_request("stock/profile2", {"symbol": symbol})
    metrics_data = finnhub_request(
        "stock/metric",
        {"symbol": symbol, "metric": "all"}
    )

    if not quote or quote.get("c", 0) == 0:
        raise HTTPException(status_code=404, detail="Stock symbol not found.")

    metrics = metrics_data.get("metric", {}) if metrics_data else {}

    return {
        "symbol": symbol,
        "company": profile.get("name") or symbol,
        "price": safe_round(quote.get("c")),
        "change": safe_round(quote.get("d")),
        "change_percent": safe_round(quote.get("dp")),
        "market_cap": format_market_cap(profile.get("marketCapitalization")),
        "pe": safe_round(metrics.get("peTTM")),
        "revenue_growth": (
            f"{safe_round(metrics.get('revenueGrowthTTMYoy'))}%"
            if metrics.get("revenueGrowthTTMYoy") is not None else "—"
        ),
        "eps": safe_round(metrics.get("epsTTM")),
        "week_52_high": safe_round(metrics.get("52WeekHigh")),
        "week_52_low": safe_round(metrics.get("52WeekLow")),
        "beta": safe_round(metrics.get("beta")),
        "risk": calculate_risk(metrics),
    }

def get_history(symbol, days=30):
    symbol = symbol.strip().upper()

    now = datetime.now(timezone.utc)
    start = now - timedelta(days=max(days + 10, 40))

    data = finnhub_request(
        "stock/candle",
        {
            "symbol": symbol,
            "resolution": "D",
            "from": int(start.timestamp()),
            "to": int(now.timestamp()),
        },
    )

    if not data or data.get("s") != "ok":
        raise HTTPException(
            status_code=404,
            detail="Historical price data is not available for this symbol."
        )

    timestamps = data.get("t", [])
    closes = data.get("c", [])

    points = []
    for ts, close in zip(timestamps, closes):
        points.append({
            "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%b %d"),
            "close": round(float(close), 2),
        })

    return points[-days:]

@app.get("/")
def root():
    return {"message": "InvestAI API is running", "market_data": "Finnhub"}

@app.get("/api/stocks/{symbol}")
def get_stock(symbol: str):
    return get_live_stock(symbol)

@app.get("/api/history/{symbol}")
def history(symbol: str, days: int = 30):
    if days < 5 or days > 365:
        raise HTTPException(status_code=400, detail="days must be between 5 and 365.")
    return {"symbol": symbol.upper(), "points": get_history(symbol, days)}

@app.post("/api/analyze")
def analyze_stock(request: AnalysisRequest):
    stock = get_live_stock(request.symbol)

    return {
        "symbol": stock["symbol"],
        "outlook": "AI analysis coming next",
        "confidence": "Not calculated yet",
        "summary": (
            f"{stock['company']} is currently trading at ${stock['price']}. "
            f"It moved {stock['change_percent']}% today. "
            f"Its current P/E is {stock['pe']}, beta is {stock['beta']}, "
            f"and the preliminary risk level is {stock['risk']}."
        ),
        "strengths": [
            "Live market data is connected",
            "Company fundamentals are being pulled from Finnhub",
            "InvestAI can research many stock symbols",
        ],
        "risks": [
            "Daily price movement does not determine long-term value",
            "Some Finnhub metrics may be unavailable for certain companies or plans",
            "AI analysis should use current sources and multiple financial metrics",
        ],
        "questions_to_consider": [
            "How fast are revenue and earnings growing?",
            "Is the stock expensive compared with its fundamentals?",
            "How volatile is the stock compared with the broader market?",
        ],
        "disclaimer": "Educational research support only. This is not personalized investment advice."
    }
