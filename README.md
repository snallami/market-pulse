# Market Pulse

A GitHub Pages dashboard with source-hosted TradingView market quotes and saved daily reference rates from the U.S. Treasury and ECB.

## Data sources

- **Futures and Bitcoin:** TradingView's free hosted Market Overview widget. It serves its own data; this repository does not copy or archive those quotes. Futures data may be delayed and individual symbols may be unavailable in widgets.
- **Treasury yields:** Official daily par yield curve feed, 3-month, 5-year, 10-year, and 30-year maturities.
- **Forex:** Official ECB daily EUR reference rates. EUR/USD is direct; USD/JPY and GBP/USD are calculated crosses. These are daily reference rates, not evening spot quotes.

Each table lists its source's effective date. Changes compare with the prior observation. On weekends or holidays, the latest published business-day rate remains visible.

## Publish

1. Create a public repository under `snallami` named `market-pulse` and push this project to its `main` branch.
2. In **Settings → Pages**, set **Build and deployment → Source** to **GitHub Actions**.
3. In **Actions**, run **Update daily market snapshot** once. The site URL will be `https://snallami.github.io/market-pulse/`.

The workflow updates the official reference rates daily at **7:15 p.m. America/New_York**, archives each successful day's data, commits it, and deploys the site. A source failure keeps the prior snapshot. GitHub can delay scheduled runs.

Local update: `python3 scripts/update_market_data.py` (requires internet access). Local preview: `python3 -m http.server 8000` and open `http://localhost:8000`.
