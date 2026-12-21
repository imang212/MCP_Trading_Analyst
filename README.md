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

## Analyze Any Asset
Both the **MCP server (OpenCode)** and the **Streamlit dashboard** can analyze **any valid Yahoo Finance ticker**—`DEFAULT_WATCHLIST` is only used as a quick-start default, not as a restriction:

- **Equities & ETFs:** e.g. `AAPL`, `NVDA`, `CEZ.PR`, `NOKIA.HE`, `SPY`, `QQQ`
- **Commodities & Futures:** e.g. `GC=F`, `CL=F`
- **Forex:** e.g. `EURUSD=X`, `USDCZK=X`
- **Crypto & Indices:** e.g. `BTC-USD`, `ETH-USD`, `^GSPC`

In the **Dashboard** (`Asset Analysis`, `Backtesting`, and `MCP Analyst`), use the 3-mode ticker selector to switch between **Watchlist**, **Custom ticker**, or **Search by name**. In **Market Scanner**, you can add comma-separated custom tickers alongside the watchlist.

## Installation & Environment Setup
### Option 1: Using `uv` (Recommended)
Install `uv` if it is not already available on your machine:

```bash
# Linux / macOS
curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh
```

Clone the repository and let `uv` automatically create `.venv` and install dependencies:

```bash
git clone [https://github.com/imang212/MCP_Trading_Analyst.git](https://github.com/imang212/MCP_Trading_Analyst.git)
cd MCP_Trading_Analyst
# Core MCP server + test dependencies
uv sync --extra dev
# Optional: include Streamlit dashboard and/or forecasting extras if defined in pyproject.toml
uv sync --extra dashboard --extra dev
uv sync --extra forecast --extra dev
# or install all optional extras:
uv sync --all-extras
```

### Option 2: Using standard `venv` and `pip`
```bash
git clone [https://github.com/imang212/MCP_Trading_Analyst.git](https://github.com/imang212/MCP_Trading_Analyst.git)
cd MCP_Trading_Analyst
python3 -m venv .venv
source .venv/bin/activate
# On Ubuntu/Debian, if python3-venv is missing:
# sudo apt install python3-venv
# Upgrade pip and install the project in editable mode with dev dependencies
python -m pip install --upgrade pip
pip install -e ".[dev]"
# Optional extras: pip install -e ".[dashboard,dev]"
```

## Running Tests
Always execute `pytest` from inside the project's virtual environment (not the system Python):

```bash
# With uv
uv run pytest -v
# Inside an activated .venv
python -m pytest -v
```

Run individual test suites if needed:

```bash
uv run pytest tests/test_indicators.py -v
uv run pytest tests/test_backtest.py -v
uv run pytest tests/test_server.py -v
```

Unit and integration tests rely on the local fixture `tests/fixtures/sample_ohlcv.csv` so they can run deterministically without live market API calls.

If you hit `ModuleNotFoundError: No module named 'fastmcp'` or `Unknown config option: asyncio_mode`, verify that `which pytest` points to `.venv/bin/pytest` (or run through `uv run pytest -v`).
Using [`uv`](https://docs.astral.sh/uv/):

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

## Data Flow Diagram
```mermaid
flowchart TB
    subgraph Core["core/ (Single Source of Truth)"]
        Data["market_data.py<br/>yfinance + search + DuckDB cache"]
        Calc["indicators / consensus /<br/>monte_carlo / backtest / forecast"]
        Data --> Calc
    end
    MCP["mcp_server/server.py<br/>FastMCP (stdio or HTTP :8000/mcp)"]
    UI["dashboard/app.py<br/>Streamlit Multipage UI"]
    Agent["AI Agent / Host<br/>(OpenCode, Claude Desktop)"]
    DuckDBOther["MCP_DuckDB_Analyst<br/>(Optional companion server)"]
    Calc --> MCP
    Calc -->|"Direct calls<br/>(fast charts & sliders)"| UI
    UI -.->|"fastmcp.Client<br/>(AI analyst panel)"| MCP
    Agent <-->|"stdio / Streamable HTTP"| MCP
    Agent <-.->|"Cross-server queries"| DuckDBOther
```

### MCP Surface
- **Resources**
  - `market://watchlist`
  - `market://assets/{ticker}/indicators`
- **Tools**
  - `search_ticker(query, max_results=5)` — resolve a company name or keyword to Yahoo Finance tickers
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

## Example Prompt (Analyze Any Asset with All Tools)
Run this prompt in **OpenCode** (or any connected MCP host) to exercise all analytical tools in one workflow:

```text
Perform a complete technical and quantitative analysis of NVIDIA using all available MCP trading tools:
1. Call search_ticker(query="NVIDIA") to confirm the exact Yahoo Finance ticker symbol (use NVDA).
2. Call analyze_asset(ticker="NVDA", period="1y", interval="1d") and summarize all technical indicators (EMA 12/26, RSI 14, Bollinger Bands, MACD, ATR 14) and the voting consensus.
3. Call scan_market(tickers=["NVDA", "AMD", "MSFT", "QQQ"], period="6mo", interval="1d") to compare NVDA's signal score against peers.
4. Call run_monte_carlo(ticker="NVDA", horizon_days=30, simulations=1000, period="1y") and report the percentile outcomes and downside tail risk (VaR).
5. Call backtest(ticker="NVDA", fast_span=12, slow_span=26, initial_capital=10000, fee_bps=5, period="1y") and report total return, buy-and-hold comparison, Sharpe ratio, max drawdown, and win rate.
6. Call forecast(ticker="NVDA", horizon_days=30, period="2y") if the [forecast] extra is installed; otherwise note that Prophet is unavailable.

Base all numbers strictly on the MCP tool outputs, highlight any conflicting signals between indicators, and present the final summary as a clean table.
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

## Running Tests
Always run `pytest` inside the project virtual environment (not the system Python). All CI tests run completely offline using `tests/fixtures/sample_ohlcv.csv`:

```bash
# With uv (recommended)
uv run --extra dev pytest -v
# Inside an activated .venv
python -m pytest -v
# Individual test suites
uv run pytest tests/test_indicators.py -v
uv run pytest tests/test_backtest.py -v
uv run pytest tests/test_server.py -v
```

If you see `ModuleNotFoundError: No module named 'fastmcp'` or `Unknown config option: asyncio_mode`, verify that `which pytest` points to `.venv/bin/pytest` (or run through `uv run pytest -v`).


## License
MIT — see [LICENSE](LICENSE).
