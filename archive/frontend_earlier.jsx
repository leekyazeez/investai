import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Bot,
  Search,
  Star,
  TrendingUp,
  WalletCards,
  BookOpen,
  ShieldAlert,
} from "lucide-react";
import "./styles.css";

const fallback = {
  symbol: "NVDA",
  company: "NVIDIA Corporation",
  price: 0,
  change: 0,
  change_percent: 0,
  market_cap: "—",
  pe: "—",
  revenue_growth: "—",
  eps: "—",
  week_52_high: "—",
  week_52_low: "—",
  beta: "—",
  risk: "—",
};

function PriceChart({ points }) {
  if (!points || points.length < 2) {
    return (
      <div className="chart-empty">
        Historical chart unavailable for this symbol.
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
  const first = points[0].close;
  const last = points[points.length - 1].close;
  const periodChange = ((last - first) / first) * 100;

  return (
    <div className="real-chart">
      <div className="chart-topline">
        <span>30-day price history</span>
        <b className={periodChange >= 0 ? "positive" : "negative"}>
          {periodChange >= 0 ? "+" : ""}{periodChange.toFixed(2)}%
        </b>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="30 day stock price chart">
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
  const [symbol, setSymbol] = useState("NVDA");
  const [stock, setStock] = useState(fallback);
  const [analysis, setAnalysis] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [watchlist, setWatchlist] = useState(["AAPL", "MSFT", "VOO"]);

  async function lookupStock() {
    setLoading(true);
    setAnalysis(null);

    try {
      const ticker = symbol.trim().toUpperCase();

      const [stockResponse, historyResponse] = await Promise.all([
        fetch(`http://127.0.0.1:8000/api/stocks/${ticker}`),
        fetch(`http://127.0.0.1:8000/api/history/${ticker}?days=30`),
      ]);

      if (!stockResponse.ok) {
        throw new Error("Stock not found");
      }

      const stockData = await stockResponse.json();
      setStock(stockData);

      if (historyResponse.ok) {
        const historyData = await historyResponse.json();
        setHistory(historyData.points || []);
      } else {
        setHistory([]);
      }

      const analysisResponse = await fetch("http://127.0.0.1:8000/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          symbol: ticker,
          goal: "long-term investing",
          risk_tolerance: "moderate",
        }),
      });

      if (analysisResponse.ok) {
        const aiData = await analysisResponse.json();
        setAnalysis(aiData);
      }
    } catch (error) {
      alert("Could not load that ticker. Check the symbol and your backend terminal.");
    } finally {
      setLoading(false);
    }
  }

  function toggleWatchlist() {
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

        <nav>
          <button className="nav active"><TrendingUp size={18}/> Dashboard</button>
          <button className="nav"><Bot size={18}/> AI Assistant</button>
          <button className="nav"><Star size={18}/> Watchlist</button>
          <button className="nav"><WalletCards size={18}/> Portfolio</button>
          <button className="nav"><BookOpen size={18}/> Journal</button>
        </nav>

        <div className="sidebar-note">
          <ShieldAlert size={18}/>
          <p>Research and education first. Real-money trading comes later.</p>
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
          <button onClick={lookupStock}>
            {loading ? "Loading..." : "Analyze"}
          </button>
        </section>

        <section className="stats-grid">
          <article className="card">
            <span>Paper Portfolio</span>
            <strong>$10,000.00</strong>
            <small>Practice balance</small>
          </article>
          <article className="card">
            <span>Today's Change</span>
            <strong className="positive">+$126.44</strong>
            <small>+1.28%</small>
          </article>
          <article className="card">
            <span>Watchlist</span>
            <strong>{watchlist.length}</strong>
            <small>{watchlist.join(" · ") || "No stocks yet"}</small>
          </article>
        </section>

        <section className="workspace">
          <article className="stock-card">
            <div className="stock-header">
              <div>
                <p className="ticker">{stock.symbol}</p>
                <h2>{stock.company}</h2>
              </div>
              <button className="secondary" onClick={toggleWatchlist}>
                <Star size={17}/>
                {watchlist.includes(stock.symbol) ? "Watching" : "Watch"}
              </button>
            </div>

            <div className="price-row">
              <strong>
                {stock.price === 0 ? "Search a ticker" : `$${stock.price}`}
              </strong>
              {stock.price !== 0 && (
                <span className={stock.change >= 0 ? "positive" : "negative"}>
                  {stock.change >= 0 ? "+" : ""}
                  {stock.change} ({stock.change_percent}%)
                </span>
              )}
            </div>

            <PriceChart points={history} />

            <div className="metrics">
              <div><span>Market cap</span><b>{stock.market_cap}</b></div>
              <div><span>P/E</span><b>{stock.pe}</b></div>
              <div><span>Revenue growth</span><b>{stock.revenue_growth}</b></div>
              <div><span>Risk</span><b>{stock.risk}</b></div>
              <div><span>EPS</span><b>{stock.eps}</b></div>
              <div><span>52W high</span><b>{stock.week_52_high}</b></div>
              <div><span>52W low</span><b>{stock.week_52_low}</b></div>
              <div><span>Beta</span><b>{stock.beta}</b></div>
            </div>
          </article>

          <article className="ai-card">
            <div className="ai-title">
              <div className="ai-icon"><Bot size={20}/></div>
              <div>
                <p className="eyebrow">AI ANALYSIS</p>
                <h2>{analysis ? analysis.outlook : "Ready to analyze"}</h2>
              </div>
            </div>

            {analysis ? (
              <>
                <p className="analysis-summary">{analysis.summary}</p>

                <h3>Strengths</h3>
                <ul>{analysis.strengths.map((x) => <li key={x}>{x}</li>)}</ul>

                <h3>Risks</h3>
                <ul>{analysis.risks.map((x) => <li key={x}>{x}</li>)}</ul>

                <div className="disclaimer">{analysis.disclaimer}</div>
              </>
            ) : (
              <div className="empty-ai">
                Search a ticker and InvestAI will load live market data and fundamentals.
              </div>
            )}
          </article>
        </section>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
