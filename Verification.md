# InvestAI 0.7.1 verification

Clean baseline ff396f8. Provider requests were mocked. Browser and startup checks used local servers.

## Baseline · python tests/smoke_mock.py

```text
PASS health and root
PASS CORS localhost
PASS CORS 127.0.0.1
PASS normalized snapshot
PASS metrics and units
PASS four requests, 60 calendar days, last 30 sessions
PASS data completeness
PASS verified metric display
PASS SDK structured output and cache reuse
PASS quote expires first
PASS stale snapshot
PASS cache reset
PASS dots and hyphens, nullable metrics
PASS unknown ticker
PASS validation
PASS history bounds
PASS short history UTC
PASS no history
PASS Finnhub provider_auth 401
PASS Finnhub access_denied 403
PASS Finnhub provider_limit 429
PASS Finnhub provider_error 500
PASS Finnhub provider_error 503
PASS Finnhub timeout 504
PASS AI quota 429
PASS AI model 404
PASS AI timeout 504
PASS errors never cached
PASS IP limit
PASS reset
PASS malformed quote
PASS mismatched candles
PASS unparsed AI response
PASS missing AI configuration
PASS reject citation invented
PASS reject citation high_52w
PASS reject missing fundamentals
PASS reject unavailable metric in prose
PASS reject strong buy
PASS reject buy rating
PASS reject sell now
PASS reject guaranteed return
PASS reject price target of
PASS reject you should buy
PASS reject You SHOULD Sell
PASS reject unsupported figure Return of 99%
PASS reject unsupported figure {{high_52w}}
PASS reject unsupported figure {{price}}
PASS schema bounds strengths
PASS schema bounds risks
PASS schema bounds questions
PASS concurrent cold lookup deduplicated
PASS proxy trust False
PASS proxy trust True
54/54 mocked checks passed
```

## Baseline · npm run build

```text

> investai-frontend@0.7.0 build
> vite build

vite v6.4.6 building for production...
transforming...
✓ 1573 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.39 kB │ gzip:  0.27 kB
dist/assets/index-CoNkQpW5.css    5.06 kB │ gzip:  1.82 kB
dist/assets/index-CY1Ra0O4.js   235.40 kB │ gzip: 73.59 kB
✓ built in 4.18s
npm notice
npm notice New major version of npm available! 11.19.1 -> 12.2.3
npm notice Changelog: https://github.com/npm/cli/releases/tag/v12.2.3
npm notice To update run: npm install -g npm@12.2.3
npm notice
```

## Final · python tests/smoke_mock.py

```text
PASS health and root
PASS CORS localhost
PASS CORS 127.0.0.1
PASS normalized snapshot
PASS metrics and units
PASS four requests, 60 calendar days, last 30 sessions
PASS data completeness
PASS verified metric display
PASS compact cap and exact value
PASS preserve fractional millions
PASS distinct daily labels
PASS four fundamentals and units
PASS SDK structured output and cache reuse
PASS quote expires first
PASS stale snapshot
PASS cache reset
PASS dots and hyphens, nullable metrics
PASS new fundamentals nullable
PASS unknown ticker
PASS validation
PASS history bounds
PASS short history UTC
PASS no history
PASS Finnhub provider_auth 401
PASS Finnhub access_denied 403
PASS Finnhub provider_limit 429
PASS Finnhub provider_error 500
PASS Finnhub provider_error 503
PASS Finnhub timeout 504
PASS AI quota 429
PASS AI model 404
PASS AI timeout 504
PASS errors never cached
PASS IP limit
PASS reset
PASS malformed quote
PASS mismatched candles
PASS unparsed AI response
PASS missing AI configuration
PASS reject citation invented
PASS reject citation high_52w
PASS reject missing fundamentals
PASS reject unavailable metric in prose
PASS reject strong buy
PASS reject buy rating
PASS reject sell now
PASS reject guaranteed return
PASS reject price target of
PASS reject you should buy
PASS reject You SHOULD Sell
PASS reject unsupported figure Return of 99%
PASS reject unsupported figure {{high_52w}}
PASS reject unsupported figure {{price}}
PASS schema bounds strengths
PASS schema bounds risks
PASS schema bounds questions
PASS concurrent cold lookup deduplicated
PASS proxy trust False
PASS proxy trust True
PASS educational terms Beta of 1.0 is a market benchmark.
PASS educational terms A beta of 1.0 tracks the benchmark.
PASS educational terms Compare the 52-week range in the 10-K and 10-Q with the S&P 500 over 12 months.
PASS educational terms Compare against a threshold of 0%, above 0 and below 1.
PASS block raw figure or placeholder Beta is 1.0.
PASS block raw figure or placeholder The company has a beta of 1.0.
PASS block raw figure or placeholder Its 52-week high was reached.
PASS block raw figure or placeholder Revenue grew 0%.
PASS block raw figure or placeholder A beta of 1.05
PASS block raw figure or placeholder {{...}}
PASS block raw figure or placeholder {{invented}}
PASS block raw figure or placeholder Above 100
PASS block raw figure or placeholder Profit was 1 billion.
PASS verified missing category
PASS no false missing category
PASS no uncited assertion
PASS LRU evicts whole symbol
PASS bounded IP tracking
PASS expired buckets pruned
PASS daily limit shared across IPs, no outbound call
PASS UTC rollover
PASS reset daily limit
PASS provider failure counts toward cap
PASS atomic budget under contention
PASS zero daily budget disables AI
84/84 mocked checks passed
```

## Final · npm run build

```text

> investai-frontend@0.7.1 build
> vite build

vite v6.4.6 building for production...
transforming...
✓ 1573 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.39 kB │ gzip:  0.26 kB
dist/assets/index-CoNkQpW5.css    5.06 kB │ gzip:  1.82 kB
dist/assets/index-C6s2msJ0.js   235.66 kB │ gzip: 73.67 kB
✓ built in 2.50s
npm notice
npm notice New major version of npm available! 11.19.1 -> 12.2.3
npm notice Changelog: https://github.com/npm/cli/releases/tag/v12.2.3
npm notice To update run: npm install -g npm@12.2.3
npm notice
```

## Local HTTP and Chromium · python tests/browser.py

```text
{"status":"ok"}
    <title>InvestAI</title>
access-control-allow-origin: http://localhost:5173
access-control-allow-origin: http://127.0.0.1:5173
PASS mocked configuration error
PASS explicit analysis, independent retries and stale chart/AI
PASS watchlist persistence and failed lookup clearing
PASS citations, questions, completeness, chart isolation and mobile width
PASS expired snapshot refresh without automatic AI
```
