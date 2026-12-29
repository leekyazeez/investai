import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Bot,
  Search,
  Star,
  TrendingUp,
  ShieldAlert,
} from "lucide-react";
import "./styles.css";

const api = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "") + "/api";
const emptyStock = {};
const planMessage = "Historical price chart requires a paid market-data plan";
const stamp = value => value ? new Date(value).toLocaleString() : "unavailable";

const metricTime = m => m ? (m.time_source === "retrieved" ? "Fetched " : "Quote time · ") + stamp(m.as_of) : "Time unavailable";

function Research({note}) {
  const metrics = Object.fromEntries(note.metrics.map(m => [m.metric_id, m]));
  const {quote, fundamentals, missing_fields} = note.data_completeness;
  return <>
    <div className="coverage">
      {[["Quote", quote], ["Fundamentals", fundamentals]].map(([label, group]) =>
        <React.Fragment key={label}>
          <strong>{label} · {group.available_count} of {group.total_count} available</strong>
          <progress aria-label={label + " completeness"} value={group.available_count} max={group.total_count}/>
        </React.Fragment>)}
      {!!missing_fields.length && <small>Unavailable · {missing_fields.map(id => metrics[id].name).join(", ")}</small>}
    </div>
    <p className="analysis-summary">{note.summary}</p>
    {["strengths", "risks"].map(group => <section key={group}>
      <h3>{group === "strengths" ? "Strengths" : "Risks"}</h3>
      <ul>{note[group].map((item,i) => <li key={i}>
        <strong>{item.title}</strong><br/>{item.explanation}
        <div className="sources">{item.citations.map(id => {
          const m = metrics[id];
          return <span key={id} title={metricTime(m)}>{m.name} · {m.display}</span>;
        })}</div>
      </li>)}</ul>
    </section>)}
    <h3>Questions to research</h3>
    <ol>{note.questions.map((q,i) => <li key={i}>{q}</li>)}</ol>
    <div className="disclaimer">{note.disclaimer}</div>
  </>;
}

function PriceChart({ points, loading, periodChange }) {
  if (loading) {
    return <div className="chart-empty skeleton" role="status">Loading historical chart…</div>;
  }

  if (!points || points.length < 2) {
    return (
      <div className="chart-empty">
        {points?.length ? points[0].date + " · " + points[0].close : "No history available."}
      </div>
    );
  }

  const width = 760;
  const height = 220;
  const pad = 16;

  const values = points.map((p) => p.close);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const coords = points.map((p, i) => {
    const x = pad + (i / (points.length - 1)) * (width - pad * 2);
    const y = pad + ((max - p.close) / range) * (height - pad * 2);
    return { x, y, ...p };
  });

  const polyline = coords.map((p) => `${p.x},${p.y}`).join(" ");
  return (
    <div className="real-chart">
      <div className="chart-topline">
        <span>{points.length} trading days</span>
        {periodChange && <b className={periodChange.startsWith("-") ? "negative" : "positive"}>{periodChange}</b>}
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Daily stock price chart">
        <polyline
          points={polyline}
          fill="none"
          stroke="currentColor"
          strokeWidth="5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>

      <div className="chart-labels">
        <span>{points[0].date}</span>
        <span>{points[points.length - 1].date}</span>
      </div>
    </div>
  );
}

function App() {
  const [symbol, setSymbol] = useState("AAPL");
  const [stock, setStock] = useState(emptyStock);
  const [analysis, setAnalysis] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [chartLoading, setChartLoading] = useState(false);
  const [watchlist, setWatchlist] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem("watchlist"));
      if (Array.isArray(saved) && saved.every(x => typeof x === "string")) return saved;
    } catch {}
    return ["AAPL", "MSFT", "VOO"];
  });
  const [storageError, setStorageError] = useState("");
  React.useEffect(() => {
    try {
      localStorage.setItem("watchlist", JSON.stringify(watchlist));
      setStorageError("");
    } catch { setStorageError("Watchlist changes are temporary in this browser."); }
  }, [watchlist]);

  const current = React.useRef(0);
  const [stockError, setStockError] = useState("");
  const [chartError, setChartError] = useState("");
  const [aiError, setAiError] = useState("");
  const [expired, setExpired] = useState(false);
  const [thinking, setThinking] = useState(false);

  async function run(id, path, busy, error, success, body) {
    busy(true);
    error("");
    try {
      const response = await fetch(api + path, body ? {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify(body)
      } : {});
      const data = await response.json();
      if (current.current !== id) return;
      if (path === "/analyze") setExpired(response.status === 409);
      if (response.status === 403 && path.startsWith("/history/")) error(planMessage);
      else if (!response.ok) error(data.detail?.message || "Request failed (" + response.status + ").");
      else success(data);
    } catch {
      if (current.current === id) error("Cannot read the response. Check the API connection.");
    } finally {
      if (current.current === id) busy(false);
    }
  }

  function loadHistory(ticker) {
    run(current.current, "/history/" + ticker + "?days=30", setChartLoading,
        setChartError, setHistory);
  }

  function analyze() {
    run(current.current, "/analyze", setThinking, setAiError, setAnalysis,
        {symbol: stock.symbol, snapshot: stock.snapshot});
  }

  function lookupStock(requested) {
    setExpired(false);
    const id = ++current.current;
    const ticker = (typeof requested === "string" ? requested : symbol).trim().toUpperCase();
    setStock(emptyStock);
    setAnalysis(null);
    setThinking(false);
    setHistory([]);
    setChartError("");
    setChartLoading(false);
    setAiError("");
    setLoading(false);
    if (!/^[A-Z0-9]+([.-][A-Z0-9]+)*$/.test(ticker) || ticker.length > 12) {
      setStockError("Enter a valid ticker such as BRK.B.");
      return;
    }
    run(id, "/stocks/" + ticker, setLoading, setStockError, data => {
      setStock(data);
      loadHistory(data.symbol);
    });
  }

  const values = Object.fromEntries((stock.metrics || []).map(m => [m.metric_id, m.display ?? "—"]));

  function toggleWatchlist() {
    if (!stock.symbol) return;

    const ticker = stock.symbol;
    setWatchlist((current) =>
      current.includes(ticker)
        ? current.filter((item) => item !== ticker)
        : [...current, ticker]
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><TrendingUp size={22} /></div>
          <span>InvestAI</span>
        </div>

        <div className="sidebar-note">
          <ShieldAlert size={18}/>
          <p>Research and education first. No personalized advice.</p>
        </div>
      </aside>

      <main>
        <header>
          <div>
            <p className="eyebrow">INVESTMENT RESEARCH COPILOT</p>
            <h1>Good morning.</h1>
            <p className="muted">
              Research investments, understand risk, and test ideas before using real money.
            </p>
          </div>
        </header>

        <section className="search-panel">
          <Search size={20}/>
          <input
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && lookupStock()}
            placeholder="Search a stock ticker..."
          />
          <button onClick={lookupStock} >
            {loading ? "Loading..." : "Search"}
          </button>
        </section>

        {stockError && <p role="alert">{stockError} <button onClick={lookupStock}>Retry lookup</button></p>}
        <section className="stats-grid">
          <article className="card">
            <span>Paper Portfolio</span>
            <strong>Unavailable</strong>
          </article>
          <article className="card">
            <span>Watchlist</span>
            <strong>{watchlist.length}</strong>
            <small>{watchlist.join(" · ") || "No stocks yet"}</small>
            {storageError && <small role="alert">{storageError}</small>}
          </article>
        </section>

        <section className="workspace">
          <article className="stock-card">
            <div className="stock-header">
              <div>
                <p className="ticker">{stock.symbol || "—"}</p>
                <h2>{stock.company || "Search for a company"}</h2>
              </div>
              <button className="secondary" disabled={!stock.symbol} onClick={toggleWatchlist}>
                <Star size={17}/>
                {stock.symbol && watchlist.includes(stock.symbol) ? "Watching" : "Watch"}
              </button>
            </div>

            {loading ? <div role="status" className="skeleton">Loading stock…</div> : stock.symbol && <>
              <div className="price-row">
                <strong>{values.price}</strong>
                <span className={stock.change == null ? "" : stock.change >= 0 ? "positive" : "negative"}>
                  {values.change} ({values.change_percent})
                </span>
              </div>
              <div className="timestamps">
                <span>{metricTime(stock.metrics?.find(m => m.metric_id === "price"))}</span>
                <span>Fundamentals · Fetched {stamp(stock.fundamentals_fetched_at)}</span>
              </div>
              {chartError ? <p className={chartError === planMessage ? "info" : ""}
                role={chartError === planMessage ? "status" : "alert"}>
                <span>{chartError}</span>
                <button onClick={() => loadHistory(stock.symbol)}>Retry chart</button></p>
                : <PriceChart points={history.points} periodChange={history.period_change} loading={chartLoading} />}
              <div className="metrics">
                {stock.metrics?.filter(m => !["price", "change", "change_percent"].includes(m.metric_id)).map(m => <div key={m.metric_id} title={metricTime(m)}>
                  <span>{m.name}</span><b>{m.display ?? "—"}</b>
                </div>)}
                <div><span>Beta volatility</span><b>{stock.risk ?? "—"}</b></div>
              </div>
            </>}
          </article>

          <article className="ai-card">
            <div className="ai-title">
              <div className="ai-icon"><Bot size={20}/></div>
              <div>
                <p className="eyebrow">AI ANALYSIS</p>
                <h2>{analysis ? analysis.symbol + " research" : thinking ? "Reading the snapshot" : "Ready to analyze"}</h2>
              </div>
            </div>

            {aiError && <p role="alert"><span>{aiError}</span>
              {expired ? <button onClick={() => {
                setSymbol(stock.symbol);
                lookupStock(stock.symbol);
              }}>Refresh stock</button> : <button onClick={analyze}>Retry analysis</button>}</p>}
            {thinking ? <div role="status" className="skeleton">Analyzing…</div>
              : analysis ? <Research note={analysis}/> : !aiError && <>
                <button className="secondary" disabled={!stock.symbol} onClick={analyze}>Analyze with AI</button>
                <div className="empty-ai">AI analysis runs only when requested. A dash means data is unavailable.</div>
              </>}
          </article>
        </section>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
