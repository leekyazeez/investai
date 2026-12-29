"""Stable IDs and display values shared by the dashboard and model."""

FIELDS = {
    "price": ("price", "Share price", "money"),
    "change": ("change", "Daily change", "money"),
    "change_percent": ("change_percent", "Daily change (%)", "%"),
    "market_cap": ("market_cap", "Market cap", "money"),
    "pe_ttm": ("pe", "Trailing P/E", "×"),
    "eps_ttm": ("eps", "Trailing EPS", "money"),
    "revenue_growth_yoy": ("revenue_growth", "Revenue growth (YoY)", "%"),
    "gross_margin_ttm": ("gross_margin_ttm", "Gross margin (TTM)", "%"),
    "net_margin_ttm": ("net_margin_ttm", "Net margin (TTM)", "%"),
    "debt_to_equity": ("debt_to_equity", "Debt to equity (quarterly)", "×"),
    "roe_ttm": ("roe_ttm", "Return on equity (TTM)", "%"),
    "beta": ("beta", "Beta", "ratio"),
    "high_52w": ("week_52_high", "52-week high", "money"),
    "low_52w": ("week_52_low", "52-week low", "money"),
}


QUOTE_IDS = {"price", "change", "change_percent"}


def completeness(items):
    missing = [m["metric_id"] for m in items if m["value"] is None]
    return dict(
        available_count=len(items) - len(missing),
        total_count=len(items),
        missing_fields=missing,
    )


def compact_cap(value, currency):
    if value is None:
        return None
    prefix = "$" if currency == "USD" else currency + " "
    for scale, suffix in (
        (10**12, "T"),
        (10**9, "B"),
        (10**6, "M"),
        (1000, "K"),
        (1, ""),
    ):
        if abs(value) >= scale or scale == 1:
            amount = f"{value/scale:.2f}".rstrip("0").rstrip(".")
            return prefix + amount + suffix


def metrics(stock):
    result = []
    for key, (field, name, unit) in FIELDS.items():
        value = stock[field]
        quote = key in QUOTE_IDS
        provider_time = stock["quote_at"] if quote else None
        fetched = stock["quote_fetched_at" if quote else "fundamentals_fetched_at"]
        if unit == "money":
            unit = stock["currency"] or "currency unknown"
            display = f"{value:,.2f} {unit}" if value is not None else None
            if key == "change":
                name = "Daily change ($)" if unit == "USD" else f"Daily change ({unit})"
            if key == "market_cap":
                display = compact_cap(value, unit)
        else:
            display = (
                f"{value:g}{'' if unit=='ratio' else unit}"
                if value is not None
                else None
            )
        result.append(
            dict(
                metric_id=key,
                name=name,
                value=value,
                unit=unit,
                display=display,
                as_of=provider_time or fetched,
                time_source="quote" if provider_time else "retrieved",
            )
        )
    return result
