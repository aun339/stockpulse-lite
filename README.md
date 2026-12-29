# StockPulse Lite

Explore retail demand, reconcile credits, find slow sellers and estimate one month's sales. [Read the report](reports/REPORT.md) or [inspect all charts](reports/analysis.png).

![Overview](reports/dashboard.png)

## Start locally

The Windows ZIP includes the built frontend and a compressed SQLite snapshot. Extract the folder and double-click **Start StockPulse.cmd**. It uses uv and Python 3.12 on a new machine, requiring internet for dependency installation. The browser opens at http://127.0.0.1:8000. Keep the terminal open. Press Ctrl+C to stop. If using a Git checkout, install Node 24 and npm first.

Alternatively run `docker compose up --build` from this directory and open http://localhost:5173. The backend unpacks data/retail.db.gz on first start. It needs a writable data directory.

### Development

From backend in a Python 3.12 virtual environment run `python -m pip install -r analysis.txt`, then `python -m uvicorn main:app --port 8000`. In a separate frontend terminal run `npm ci` and `npm run dev`. The frontend uses React, Vite, CSS and Recharts. FastAPI runs read-only SQLite queries, caches recent results and returns JSON.

Open http://127.0.0.1:8000/docs for the API. GET /options supplies markets and forecast choices. /summary, /transactions, /products and /ask accept start and end as inclusive ISO dates and country as an exact name. Try /products?watch=true&download=true, /transactions?q=22423&page=0, /forecast?code=22423 and /ask?q=top+products. Product exports cover the chosen dates and market, independent of search and sort.

Run `python -m unittest -v` from backend. For a browser test, stop both servers, run `npm run build` from frontend, then `python smoke.py` from the root with Chrome installed. The test launches temporary servers and saves a screenshot.

## Rebuild and explain

Data by Daqing Chen, [Online Retail II](https://doi.org/10.24432/C5CG6D), UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [Kaggle](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci). The snapshot is a cleaned and transformed derivative containing historical invoice and customer codes. Keep the original CSV outside Git. With the server stopped, copy online_retail_II.csv to backend/data/raw.csv and run `python prepare.py` in backend. This recreates the database, estimates, results.json, holdout predictions and 12 charts. Restart the server to clear caches.

The assistant routes supported totals and top-revenue questions to SQL. Use filters or a complete quarter like Q3 2011. It cannot interpret arbitrary questions. For guidance, assistant.py contains short original reference notes, including a paraphrase of [Shopify's purchase frequency definition](https://www.shopify.com/ae/blog/basic-ecommerce-metrics) and UCI field notes. LangChain composes retrieval and extractive answers. FAISS uses normalized hashed keyword vectors over topic aliases. This is a limited lexical retriever without a neural model, external LLM or API key. Test new aliases against unrelated questions before expanding coverage.

## Hosting checklist

1. Connect the repository to Railway from the root on main. The root Dockerfile packages FastAPI and the compressed snapshot. Railway supplies PORT and checks /health. Generate a public domain in the service networking settings. Review account credit limits before deployment.
2. Import frontend on Vercel using Vite. Set VITE_API_URL to the HTTPS Railway origin without a trailing slash, build with npm run build and publish dist. Set Railway's FRONTEND_URL to the exact Vercel origin without a trailing slash. Redeploy the frontend whenever its API URL changes.
3. Verify /health, /docs, filtered totals, CSV, forecast and assistant after deployment. Allow for cold starts. The demo has no authentication. Serve only data suitable for public access.

## Live application

[Open StockPulse Lite](https://stockpulse-lite-nu.vercel.app) · [FastAPI documentation](https://stockpulse-lite-api-production.up.railway.app/docs) · [API health](https://stockpulse-lite-api-production.up.railway.app/health)

The Vercel production site connects to Railway. The hosted overview returned 40,077 orders and £19,013,836.25 net sales. Product rankings, transaction rows, a forecast and both assistant routes were verified in the browser. Initial overview and transaction queries can take several seconds because the database contains over a million lines. Railway was deployed on trial credits. Check the workspace balance before a demonstration. Docker Compose has not been tested locally.
