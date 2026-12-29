from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from . import config, cache
from .metrics import metrics
from .schemas import AnalysisRequest, Ticker, normalize
from .providers import finnhub, openai_client
from .errors import fail


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        cache.reset_cache()
        cache.reset_limits()


app = FastAPI(title="InvestAI API", version="0.7.1", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip() for s in config.origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {
            "detail": {
                "code": "validation",
                "message": "Check ticker, history range and input lengths.",
            }
        },
        422,
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "message": "InvestAI API is running",
        "market_data": "Finnhub",
        "ai_model": config.OPENAI_MODEL,
    }


@app.get("/api/stocks/{symbol}")
def get_stock(symbol: Ticker):
    symbol = normalize(symbol)

    stock = finnhub.stock(symbol)
    return {**stock, "metrics": metrics(stock)}


@app.get("/api/history/{symbol}")
def history(symbol: Ticker, days: int = 30):
    return finnhub.history(normalize(symbol), days)


@app.post("/api/analyze")
def analyze_stock(request: AnalysisRequest, raw: Request):
    symbol = normalize(request.symbol)

    cache.limit(cache.client_ip(raw))
    if not config.OPENAI_API_KEY:
        fail(503, "configuration", "OpenAI is not configured.")
    stock = get_stock(symbol)
    if request.snapshot and request.snapshot != stock["snapshot"]:
        fail(409, "stale", "Quote refreshed. Search again before analyzing.")
    return openai_client.analyze(stock)
