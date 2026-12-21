# MCP Trading Analyst

Modular market analytics server built with **FastMCP**, **DuckDB** OHLCV caching, and **yfinance**, with optional **Prophet** forecasting and an optional **Streamlit** dashboard.

> **Disclaimer:** This project is for educational and research purposes only and does not constitute financial advice.

## Project Structure

```text
MCP_Trading_Analyst/
├── src/mcp_trading_analyst/
│   ├── core/          # Pure analytics layer (no Streamlit, no FastMCP)
│   ├── mcp_server/    # FastMCP resources, tools, prompts & CLI entrypoint
│   └── dashboard/     # Optional Streamlit multi-page UI
├── tests/
│   ├── fixtures/      # Offline OHLCV CSV fixture for CI
│   ├── test_indicators.py
│   ├── test_backtest.py
│   └── test_server.py
├── data/              # Local DuckDB cache (gitignored)
├── .github/workflows/ci.yml
├── pyproject.toml
├── opencode.json
└── docker-compose.yml
```

## Installation

Using [`uv`](https://docs.astral.sh/uv/):

```bash
# Core + MCP server
uv sync

# Development (tests)
uv sync --extra dev

# Optional Streamlit dashboard
uv sync --extra dashboard

# Optional Prophet forecasting
uv sync --extra forecast
```

## Running the MCP Server

**stdio (default, for OpenCode / MCP clients):**

```bash
uv run mcp-trading-analyst
# or
uv run python -m mcp_trading_analyst.mcp_server.server
```

**Streamable HTTP:**

```bash
uv run mcp-trading-analyst --transport streamable-http --host 127.0.0.1 --port 8000
```

### MCP Surface

- **Resources**
  - `market://watchlist`
  - `market://assets/{ticker}/indicators`
- **Tools**
  - `analyze_asset(ticker, period="1y", interval="1d")`
  - `scan_market(tickers=None, period="6mo", interval="1d")`
  - `run_monte_carlo(ticker, horizon_days=30, simulations=1000, period="1y", seed=42)`
  - `backtest(ticker, fast_span=12, slow_span=26, initial_capital=10000.0, fee_bps=5.0, period="1y")`
  - `forecast(ticker, horizon_days=30, period="2y")` *(requires `[forecast]` extra)*
- **Prompts**
  - `asset_briefing(ticker, horizon_days=30)`
  - `portfolio_risk_review(tickers="AAPL,MSFT,SPY,GLD,BTC-USD", horizon_days=30)`

## OpenCode Configuration

`opencode.json` is preconfigured for local `stdio`. For remote Streamable HTTP, use:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "trading-analyst": {
      "type": "remote",
      "enabled": true,
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

## Running the Dashboard (Optional)

```bash
uv sync --extra dashboard
uv run streamlit run src/mcp_trading_analyst/dashboard/app.py
```

Or run both the HTTP MCP server and Streamlit side-by-side via Docker Compose:

```bash
docker compose up
```

## Testing

All CI tests run completely offline using `tests/fixtures/sample_ohlcv.csv` (no live API calls):

```bash
uv run pytest -v
```

## License

MIT — see [LICENSE](LICENSE).
