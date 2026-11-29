# LAMBDA-Q

**A Quantitative Portfolio Analytics & Risk Intelligence Terminal**

Independent financial research dashboard built with React, TypeScript, Vite, Recharts, Python, FastAPI, and `yfinance`. Includes adjusted-price historical returns, volatility, Sharpe and Sortino ratios, maximum drawdown, correlations, asset allocations, and risk-return scatterplots. Responsive across mobile and desktop.

## Local development

Requires Python 3.10+ and Node.js 20+.

**Terminal 1 — Python API**

```bash
cd backend
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Test: http://localhost:8000/api/health and http://localhost:8000/docs

**Terminal 2 — React UI**

```bash
cd frontend
npm install
cp .env.example .env   # Windows PowerShell: Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173

## Deployment

1. Push the `lambda-q` directory to GitHub.
2. Deploy the `backend` directory to a Python host such as Render using build command `pip install -r requirements.txt` and start command `uvicorn main:app --host 0.0.0.0 --port $PORT`. Set `CORS_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app` in the backend environment. Use an always-on plan if you need reliable availability.
3. In Vercel, import the GitHub repo and set **Root Directory** to `frontend`, **Framework Preset** to Vite, and **Environment Variable** `VITE_API_URL=https://YOUR-BACKEND-DOMAIN` (no trailing slash). Deploy.
4. If the Vercel URL changes, update `CORS_ORIGINS` and redeploy the backend. For local + production CORS, comma-separate the two origins.

**Note:** Vercel hosts the frontend, not the Python API in this configuration. Data refreshes every five minutes but Yahoo prices are historical/delayed, not guaranteed real-time. `yfinance` is an unofficial interface; review Yahoo's data terms and licensing before providing public or commercial access. No official Lambda branding or logo is included; seek permission before using Lambda's proprietary logo.

## Portfolio assumptions

- All public equity prices are daily auto-adjusted Yahoo Finance closes; tickers are restricted to an allowlist.
- Missing dates are aligned and filled forward before daily returns; returns are calculated on common dates.
- Daily rebalanced constant weights; no fees, taxes, or slippage.
- Annualized return is geometric; annualized volatility uses sample daily standard deviation times √252.
- Sharpe and Sortino use a 4% illustrative annual risk-free rate.
- `LAMD.PVT` is private-market reference information, not a daily traded equity. No synthetic Lambda history is generated.

Not investment advice. Independent project, not affiliated with Lambda, Inc.


## Lambda-inspired visual update (v0.2)

The frontend uses an original near-black/off-white research-terminal theme inspired by the public lambda.com website, including a CSS terminal status animation (respects reduced-motion preferences). It does not copy Lambda website source CSS, GIFs, or proprietary fonts.

The user-provided Lambda logo is stored at `frontend/public/lambda-logo.png` but **is not displayed by default**. Lambda's brand guidelines require prior written authorization to use its logo. After obtaining permission, create `frontend/.env.local` containing `VITE_SHOW_LAMBDA_LOGO=true` and restart Vite. Do not publish or redistribute the logo without authorization; remove the asset before public distribution if permission has not been granted.

The company description in the private-market section is Lambda's official boilerplate. This is an independent project and not affiliated with Lambda, Inc.

## Lambda logo

The provided Lambda logo is now displayed by default in the navigation and company research panel. To hide it, set `VITE_SHOW_LAMBDA_LOGO=false` in `frontend/.env` and restart Vite. The project remains independently developed and is not represented as an official Lambda product.
