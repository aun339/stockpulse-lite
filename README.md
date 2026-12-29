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

### Reproduce the notebook

Open [StockPulse.ipynb](StockPulse.ipynb) in Jupyter from the repository root with the analysis environment. Run all cells to check the cleaned data, inspect 12 EDA panels, create the seasonal comparison and correlation heatmap, and verify the model metrics when reports/holdout.csv is present. The ZIP includes that file. Git users can regenerate it with prepare.py. The [requirements checklist](reports/CHECKLIST.md) maps each deliverable to evidence.

### How the assistant answers

FastAPI routes supported sales requests to SQLite. The quarter-to-date question uses the selected end date. For example, the default filter yields 1 October through 9 December 2011. “Last month” means November 2011 for that same end date. Use a full quarter such as Q3 2011 or date filters for historical comparisons. The API supports gross and net product rankings, units, markets, repeat buyers, order values and totals. It cannot interpret arbitrary combinations of conditions.

For guidance, [retail.md](backend/knowledge/retail.md) contains original summaries of inventory, pricing, KPI and project references, split at headings into ten passages. [Model2Vec](https://huggingface.co/minishlab/potion-base-8M) embeds each passage and question locally. FAISS ranks cosine similarity. Topic overlap helps break ties, and low-scoring requests receive a no-match response. LangChain composes retrieval and extractive answers. The interface cites the source and links to external references where available. No hosted language model or paid key is needed. The [model notice](backend/knowledge/NOTICE.md) records the version. Use export_embeddings.py with model2vec 0.13.0 only to rebuild the included vectors. Restart the API after changing reference material.

### Architecture and configuration

React and Recharts → FastAPI → read-only SQLite snapshot, precomputed scikit-learn estimates and FAISS index. The product history API at /history?code=22086 fills zero months, scoped by date and market. Product CSV files include credits and net sales for merchandise with positive sales. Credits for products without positive sales remain in dashboard totals. See .env.example for the separate frontend and backend variables. Production data are historical. Nothing here forecasts modern sales.

## Hosting checklist

1. Connect the repository to Railway from the root on main. The root Dockerfile packages FastAPI and the compressed snapshot. Railway supplies PORT and checks /health. Generate a public domain in the service networking settings. Review account credit limits before deployment.
2. Import frontend on Vercel using Vite. Set VITE_API_URL to the HTTPS Railway origin without a trailing slash, build with npm run build and publish dist. Set Railway's FRONTEND_URL to the exact Vercel origin without a trailing slash. Redeploy the frontend whenever its API URL changes.
3. Verify /health, /docs, filtered totals, CSV, forecast and assistant after deployment. Allow for cold starts. The demo has no authentication. Serve only data suitable for public access.

## Live application

[Open StockPulse Lite](https://stockpulse-lite-nu.vercel.app) · [FastAPI documentation](https://stockpulse-lite-api-production.up.railway.app/docs) · [API health](https://stockpulse-lite-api-production.up.railway.app/health)

The Vercel production site connects to Railway. The hosted overview returned 40,077 orders and £19,013,836.25 net sales. Product rankings, transaction rows, a forecast and both assistant routes were verified in the browser. Initial overview and transaction queries can take several seconds because the database contains over a million lines. Railway was deployed on trial credits. Check the workspace balance before a demonstration. Docker Compose has not been tested locally.
