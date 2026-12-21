"""Reusable Streamlit widget for selecting a watchlist, custom, or searched ticker."""
from __future__ import annotations
import streamlit as st
from mcp_trading_analyst.core.market_data import search_tickers

@st.cache_data(ttl=3600, show_spinner="Vyhledávám tickery...")
def _cached_search(query: str, max_results: int = 8) -> list[dict[str, str | None]]:
    return search_tickers(query, max_results=max_results)

def _format_match(item: dict[str, str | None]) -> str:
    symbol = item.get("symbol") or ""
    name = item.get("name") or "Bez názvu"
    exchange = item.get("exchange") or "—"
    quote_type = item.get("quote_type") or "—"
    return f"{symbol} — {name} ({exchange} | {quote_type})"

def render_ticker_selector(
    default_tickers: list[str],
    *,
    key_prefix: str = "asset",
    in_sidebar: bool = True,
) -> str | None:
    """Render a 3-mode ticker picker: watchlist, custom symbol, or name search."""
    container = st.sidebar if in_sidebar else st

    mode = container.radio(
        "Způsob výběru aktiva",
        options=["Watchlist", "Vlastní ticker", "Hledat podle názvu"],
        horizontal=False,
        key=f"{key_prefix}_mode",
    )

    if mode == "Watchlist":
        if not default_tickers:
            container.info("Watchlist je prázdný.")
            return None
        return container.selectbox(
            "Vyber ticker",
            options=default_tickers,
            key=f"{key_prefix}_watchlist",
        )

    if mode == "Vlastní ticker":
        raw = container.text_input(
            "Zadej ticker (Yahoo Finance)",
            placeholder="např. TSLA, CEZ.PR, EURUSD=X, GC=F",
            key=f"{key_prefix}_custom",
        )
        symbol = raw.strip().upper()
        if not symbol:
            container.caption("Zadej ticker a potvrď klávesou Enter.")
            return None
        return symbol

    # Režim: Hledat podle názvu
    query = container.text_input(
        "Název firmy nebo aktiva",
        placeholder="např. NVIDIA, Nokia, ČEZ, Gold",
        key=f"{key_prefix}_search",
    ).strip()
    if len(query) < 2:
        container.caption("Zadej alespoň 2 znaky a potvrď klávesou Enter.")
        return None

    try:
        matches = _cached_search(query)
    except Exception as exc:  # noqa: BLE001
        container.error(f"Vyhledávání selhalo: {exc}")
        return None

    if not matches:
        container.warning(f"Pro dotaz '{query}' se nenašly žádné tickery.")
        return None

    selected = container.selectbox(
        "Vyber nalezený ticker",
        options=matches,
        format_func=_format_match,
        key=f"{key_prefix}_search_select",
    )
    if not selected:
        return None
    return (selected.get("symbol") or "").upper() or None