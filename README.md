# InvestAI 0.7.1

Educational stock research only. The recovered baseline (31af32a) identified itself as API 0.5.0. RECOVERY.md and archive/ are historical.

## macOS setup

Extract the archive in Downloads. Use Python 3.12 and Node 22.12+ with npm. Run in Terminal.

```bash
cd ~/Downloads/investai_mvp
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python tests/smoke_mock.py
test -f backend/.env || cp backend/.env.example backend/.env
open -e backend/.env
```

Use your existing private backend/.env in this folder or fill the two keys locally and save. Keep all secrets out of Vite. Restart after changing backend configuration.

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In another Terminal tab run

```bash
cd ~/Downloads/investai_mvp/frontend
npm ci
npm run build
npm run dev -- --host localhost --port 5173 --strictPort
```

Open http://localhost:5173. Stop both servers with Control-C. The frontend defaults to http://127.0.0.1:8000. Override VITE_API_URL in frontend/.env with an API origin without /api. CORS_ORIGINS accepts comma-separated origins. /health checks process availability only.

## Checks

The backend suite mocks HTTP transport, including the OpenAI Responses API. For optional Chromium checks run Vite as above. Playwright intercepts API requests with fixtures. No provider keys are needed. From the project root with the virtual environment active run

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

For live verification, search AAPL then MSFT. Compare quotes and time with Finnhub. Check chart dates or a separate permission error. Verify a well-formed nonexistent ticker clears previous results. Try an ETF such as VOO and confirm any absent provider metrics display dashes. On a fresh snapshot click Analyze with AI once. Compare the selected figures with the display. Stop on quota or permission errors. Check DevTools Network for status and sanitized detail.code. A 403 establishes denied access, not the exact account reason.

## API and deployment notes

- Stock fields market_cap (absolute units converted from millions) and revenue_growth (percentage points) are nullable numbers. Missing measurements are null. quote_at is provider time, while *_fetched_at records retrieval in UTC. Beta is a market sensitivity indicator, not total risk. Labels use absolute beta thresholds of 1 and 1.5.
- Send the returned snapshot with symbol to /api/analyze. A 409 requires a new lookup. The optional goal and risk_tolerance fields remain bounded for compatibility and are ignored. The model writes qualitative prose with metric placeholders. The server inserts figures and checks references.
- Errors use detail.code and detail.message. Default history spans 60 calendar days and returns up to 30 UTC daily closes.
- Cache and five analysis attempts per IP per rolling minute are per process. Use one worker and restrict forwarded headers to trusted proxies. Restart or call reset_cache() and reset_limits() in process to reset.
- Before commercial use confirm market-data licensing. Treat standard Finnhub plans as personal-use. Obtain securities-law review before charging subscribers.

## Grounded education in 0.7.1

Use the project root for imports. An existing backend/.env overrides the new OPENAI_MODEL default of gpt-6-luna. The alternative gpt-6.1-terra and default are requested identifiers. Check availability and strict Responses schema support on your account before a live trial.

GET /api/stocks/{symbol} includes metrics. POST /api/analyze returns the same metrics, a summary, strengths and risks with citations, research questions, data_completeness, symbol, snapshot and disclaimer. See [the mocked response](tests/mock_analysis.json). The example uses fictional data for the AAPL test symbol. Regenerate it with `python tests/smoke_mock.py --example`.

The 14 metric slots include both daily change measures. The response retains overall coverage and adds separate counts for three quote fields and eleven fundamentals. Nulls count as missing and zero counts as available. Coverage measures field availability only. The model receives the company, symbol, industry and metrics. Each metric has a stable ID, nullable value, unit, display string and UTC as_of. time_source indicates whether as_of is the quote timestamp or retrieval time.

The server rejects invalid citations, literal numeric claims, unsupported metric substitutions and restricted advice with HTTP 502. There is no automatic second AI request. Language checks are conservative and can reject legitimate wording. They cannot verify every qualitative inference. Compare claims with the chips and source filings.

Leave TRUST_PROXY_HEADERS=false for direct access. The startup command disables Uvicorn's own forwarded-header rewriting. Only enable the app setting when direct access is blocked and a trusted proxy overwrites X-Forwarded-For with a verified client address first. Invalid IPs fall back to the peer address. The cache and in-flight request sharing are process-local.

## Resource limits and financial data

- CACHE_MAX_SYMBOLS defaults to 500. The least recently used symbol loses both its quote and fundamentals when a new symbol exceeds capacity.
- The IP limiter prunes expired buckets on access. It admits up to 2,000 active IPs and returns HTTP 429 to new IPs when full.
- MAX_DAILY_AI_CALLS defaults to 100 across all IPs in one process. Set it to zero to disable analysis. Attempts count immediately before generation, including failed provider calls. Stale snapshots do not count. Exhaustion returns 429 with code daily_ai_limit. The in-memory counter resets at midnight UTC or process restart. Multiple workers have independent counters. This limits request count, not dollar spend. Tests can use backend.cache.reset_daily_calls().
- Market cap uses the profile currency and scales the provider value from millions before compact display formatting. The stock/metric payload supplies grossMarginTTM, netProfitMarginTTM and roeTTM as percentages and totalDebt/totalEquityQuarterly as a quarterly multiple. These mappings have only been checked with fixtures. Compare units against a live filing before relying on them.
- TTM means trailing twelve months. Fetched times describe retrieval, not financial statement dates. For a missing-data finding only, the model must send the title "Missing data", the missing metric ID as its explanation and an empty citation list. The server validates the ID and generates the displayed explanation. Other findings require citations. Common educational references and numerical benchmarks are allowed in context.

## Manual checks

- Compare the displayed quote and timestamps with provider data. Check a sparse symbol and a zero value.
- Check a chart denial separately from other failures. A 403 can also mean account permissions. Verify the cause with the provider.
- Wait over a minute before analysis, refresh the stock if prompted, then explicitly request analysis. Confirm that changing symbols never mixes findings.
- Read the summary against the citations and check long metric values at phone width. Check the configured model on a live account before release.
