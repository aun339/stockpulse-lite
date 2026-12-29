# StockPulse Lite | Requirements audit and task board

| Work item | Evidence and acceptance check | Status |
|---|---|---|
| Data preparation | backend/prepare.py, data/results.json and REPORT.md document the schema, missing values, duplicates, cancellation rules and credits. Original CSV excluded from Git. | Reconciled |
| Python EDA | StockPulse.ipynb, analysis.png and seasonality.png cover 12 panels plus product seasonality and correlations. The notebook checks signed totals and model metrics. | Executed |
| Products and anomalies | Sort by units or revenue, inspect 23843 for a reversal and 22086 for seasonality. Product descriptions substitute for absent product categories. | Implemented |
| React dashboard | Five KPIs, markets, monthly sales, orders, AOV, buyer repetition, percentiles, filters, product drill-down and searchable tables. | Tested |
| Product watchlist and report | Select the watchlist to export CSV data. REPORT.md explains leading and low-volume products and the threshold. | Tested |
| Machine learning | Historical monthly LinearRegression with lagged features, chronological holdout, previous-month baseline and MAE, RMSE and R². Select a product under Forecast. | Evaluated |
| Retail assistant | backend/knowledge, LangChain, Model2Vec and FAISS. Compare “Which products generated the most revenue this quarter?” with “How do I prevent running out of stock?” | Tested |
| API and reproducibility | FastAPI /docs, six API tests, smoke.py, requirements files, npm lock, .env.example, Dockerfiles and Compose. | See [automated checks](https://github.com/aun339/stockpulse-lite/actions) |
| Hosting | [Vercel frontend](https://stockpulse-lite-nu.vercel.app) and [Railway API](https://stockpulse-lite-api-production.up.railway.app/docs). Check trial credits before presenting. | See README |
| Version control | Main and feature branches, incremental commits, this task board and a GitHub workflow. | Private repository |
| Instructor access | The brief permits a public or instructor-approved repository. Confirm approval and reviewer access before submission. | Owner confirmation needed |
| Individual evaluation | Demonstrate the steps below and explain the code in your own words. | Student demonstration needed |

## Five-minute walkthrough

1. Change the market to France. Switch the monthly chart from revenue to orders. Explain why an invoice can have many lines.
2. Reset the filters. Compare the mean and median order values. Inspect product 23843, then 22086. Explain how a sale can be fully reversed.
3. Open the watchlist and export it. Explain why a low-volume product might be seasonal and why the file cannot establish inventory levels.
4. Compare the December 2011 estimate with November. Explain why the validation period comes after training and why the baseline has a lower average absolute error.
5. Ask for the top products this quarter, then ask about reorder points. Explain which answer comes from SQL and which from cited documents.

## Scope limits

LangGraph was optional. The assistant uses a deterministic router and extractive retrieval. Products without positive sales are excluded from the slow-mover list. Costs, profit and stock levels are unavailable. Forecasting is a historical exercise. The data end on 9 December 2011.
