"""Optional Playwright smoke test against Vite and a keyless backend."""

from playwright.sync_api import sync_playwright, expect
import os, json
from pathlib import Path

example = json.loads(Path(__file__).with_name("mock_analysis.json").read_text())

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    page.set_default_timeout(4000)
    page.goto("http://localhost:5173")
    field = page.locator("input")

    def search(name):
        field.fill(name)
        field.press("Enter")

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def visible(name):
        expect(page.get_by_text(name, exact=True)).to_be_visible()

    pending = []
    analyses = []

    def route(r):
        url = r.request.url
        if "/stocks/" in url:
            ticker = url.split("/")[-1]
            if ticker == "CONFIG":
                return r.fulfill(
                    status=503,
                    json={"detail": {"message": "Finnhub is not configured"}},
                )
            if ticker == "UNKNOWN":
                return r.fulfill(
                    status=404, json={"detail": {"message": "Unknown ticker"}}
                )
            return r.fulfill(
                json=dict(
                    company=ticker + " company",
                    symbol=ticker,
                    price=100,
                    snapshot=example["snapshot"],
                    metrics=example["metrics"],
                    quote_at=example["metrics"][0]["as_of"],
                    fundamentals_fetched_at=example["metrics"][3]["as_of"],
                )
            )
        if "/history/" in url:
            if "AAPL" in url:
                pending.append(r)
                return
            return r.fulfill(status=403, json={"detail": {"message": "History denied"}})
        analyses.append(r.request.post_data_json)
        if len(analyses) == 5:
            return r.fulfill(status=409, json={"detail": {"message": "Expired"}})
        if len(analyses) == 4:
            assert analyses[-1]["snapshot"] == example["snapshot"]
            return r.fulfill(json=example)
        if len(analyses) == 1:
            pending.append(r)
            return
        return r.fulfill(status=429, json={"detail": {"message": "Quota exhausted"}})

    page.route("**/api/**", route)
    search("CONFIG")
    expect(page.get_by_role("alert")).to_contain_text("Finnhub is not configured")
    print("PASS mocked configuration error")
    search("aapl")
    visible("AAPL company")
    visible("Loading historical chart…")
    assert not analyses
    click("Analyze with AI")
    visible("Analyzing…")
    search("bf-b")
    visible("BF-B company")
    click("Retry chart")
    click("Analyze with AI")
    click("Retry analysis")
    expect(page.get_by_text("Quota exhausted")).to_be_visible()
    assert len(pending) == 2 and len(analyses) == 3 and analyses[-1]["symbol"] == "BF-B"
    for r in pending:
        r.fulfill(
            json={
                "points": [{"date": "stale", "close": 9}],
                "summary": "stale",
                "strengths": [],
                "risks": [],
            }
        )
    page.wait_for_timeout(150)
    visible("Historical price chart requires a paid market-data plan")
    visible("Quota exhausted")
    expect(page.get_by_text("stale")).to_have_count(0)
    print("PASS explicit analysis, independent retries and stale chart/AI")
    click("Watch")
    page.reload()
    search("BF-B")
    click("Watching")
    search("UNKNOWN")
    expect(page.get_by_role("alert").filter(has_text="Unknown ticker")).to_be_visible()
    expect(page.get_by_text("BF-B company")).to_have_count(0)
    click("Retry lookup")
    expect(page.get_by_role("alert").filter(has_text="Unknown ticker")).to_be_visible()
    print("PASS watchlist persistence and failed lookup clearing")
    search("AAPL")
    visible("AAPL company")
    click("Analyze with AI")
    visible("Quote · 1 of 3 available")
    visible("Fundamentals · 9 of 11 available")
    visible("$2.5B")
    visible("57.25%")
    expect(page.get_by_text("Fundamentals · Fetched")).to_be_visible()
    visible("Beta · 1.6")
    visible("Revenue growth (YoY) · 4%")
    visible(example["questions"][0])
    pending[-1].fulfill(status=502, json={"detail": {"message": "Chart offline"}})
    expect(page.get_by_role("alert")).to_contain_text("Chart offline")
    visible(example["summary"])
    page.set_viewport_size({"width": 375, "height": 812})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("PASS citations, questions, completeness, chart isolation and mobile width")
    search("MSFT")
    visible("MSFT company")
    click("Analyze with AI")
    field.fill("EDITED")
    click("Refresh stock")
    visible("MSFT company")
    visible("Analyze with AI")
    assert len(analyses) == 5
    print("PASS expired snapshot refresh without automatic AI")
    browser.close()
