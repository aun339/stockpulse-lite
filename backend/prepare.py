"""Run once from backend/. Rebuild the read-only dashboard and forecast data."""

import sqlite3, json, gzip, shutil
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

out = Path("../reports")
out.mkdir(exist_ok=True)
raw = pd.read_csv("data/raw.csv", dtype=str)
assert list(raw) == [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]
audit = {
    "rows": len(raw),
    "missing": raw.isna().sum().to_dict(),
    "duplicates": int(raw.duplicated().sum()),
}
d = raw.drop_duplicates().copy()
del raw
d.columns = ["invoice", "code", "name", "qty", "day", "price", "customer", "country"]
d.day = pd.to_datetime(d.day, errors="coerce")
for k in ["qty", "price"]:
    d[k] = pd.to_numeric(d[k], errors="coerce")
d.customer = d.customer.str.replace(r"\.0$", "", regex=True)
cancel = d.invoice.str.upper().str.startswith("C", na=False)
audit.update(
    cancelled=int(cancel.sum()),
    negative=int((d.qty < 0).sum()),
    nonpositive_price=int((d.price <= 0).sum()),
)
valid = (
    (d.price > 0)
    & (d.qty != 0)
    & d[["qty", "invoice", "day", "code", "price"]].notna().all(axis=1)
    & (~cancel | (d.qty < 0))
)
d = d[valid].sort_values("day").copy()
d["value"] = (d.qty * d.price * 100).round().astype("int64")
d["month"] = d.day.dt.strftime("%Y-%m")
d.day = d.day.dt.strftime("%Y-%m-%d")
names = (
    d.dropna(subset=["name"])
    .drop_duplicates("code", keep="last")
    .set_index("code")
    .name
)
d["name"] = d.code.map(names).fillna("Unlabelled")
d.country = d.country.fillna("Unknown")
s = d[d.qty > 0]
audit.update(
    kept=len(d),
    excluded_after_dedup=int((~valid).sum()),
    start=d.day.min(),
    end=d.day.max(),
    gross=float(s.value.sum() / 100),
    credits=float(-d[d.qty < 0].value.sum() / 100),
    net=float(d.value.sum() / 100),
    orders=s.invoice.nunique(),
    anonymous_lines=int(s.customer.isna().sum()),
)
print(audit, flush=True)
db = sqlite3.connect("data/retail.db")
d[["invoice", "code", "qty", "day", "value", "customer", "country"]].to_sql(
    "lines", db, index=False, if_exists="replace"
)
d[["code", "name"]].drop_duplicates().to_sql(
    "products", db, index=False, if_exists="replace"
)
db.executescript("""
CREATE UNIQUE INDEX sku ON products(code);
CREATE INDEX market ON lines(country,day);
CREATE INDEX by_date ON lines(day);
CREATE INDEX by_product ON lines(code,day);
CREATE TABLE invoices AS
  SELECT day, country, invoice, customer, sum(value) AS value, sum(qty) AS qty
  FROM lines GROUP BY invoice, day, country, customer;
CREATE UNIQUE INDEX unique_invoice ON invoices(invoice);
CREATE TABLE catalog AS
  SELECT code, sum(max(qty,0)) units, sum(max(value,0))/100.0 revenue,
         -sum(min(value,0))/100.0 credits
  FROM lines WHERE code GLOB '[0-9]*' GROUP BY code HAVING sum(max(qty,0))>0;
""")
# Panel includes zero months after first observed sale. Exclude partial December.
wide = (
    s[s.month < "2011-12"].groupby(["code", "month"]).value.sum().unstack(fill_value=0)
    / 100
)
rows = []
for i in range(3, len(wide.columns) + 1):
    month = "2011-12" if i == len(wide.columns) else wide.columns[i]
    x = wide.iloc[:, :i]
    rows.append(
        pd.DataFrame(
            dict(
                month=month,
                last=x.iloc[:, -1],
                mean3=x.iloc[:, -3:].mean(axis=1),
                trend=x.iloc[:, -1] - x.iloc[:, -2],
                time=i,
                sin=np.sin(i * np.pi / 6),
                cos=np.cos(i * np.pi / 6),
                actual=wide[month] if month in wide else np.nan,
            )
        )[x.sum(axis=1) > 0]
    )
panel = pd.concat(rows).reset_index()
features = ["last", "mean3", "trend", "time", "sin", "cos"]
train = panel[panel.month < "2011-06"]
test = panel[(panel.month >= "2011-06") & (panel.month < "2011-12")].copy()
model = LinearRegression().fit(train[features], train.actual)
test["estimate"] = model.predict(test[features]).clip(0)


def scores(pred):
    return dict(
        MAE=mean_absolute_error(test.actual, pred),
        RMSE=np.sqrt(mean_squared_error(test.actual, pred)),
        R2=r2_score(test.actual, pred),
    )


audit.update(
    linear=scores(test.estimate),
    baseline=scores(test["last"]),
    train=len(train),
    test=len(test),
)
test.to_csv(out / "holdout.csv", index=False)
history = panel.dropna()
future = panel[panel.actual.isna()].copy()
model.fit(history[features], history.actual)
future["estimate"] = model.predict(future[features]).clip(0)
future[["code", "last", "mean3", "estimate"]].to_sql(
    "forecast", db, index=False, if_exists="replace"
)
audit["top"] = s.groupby("code").value.sum().nlargest(5).div(100).to_dict()
audit["uk_share"] = float(s[s.country == "United Kingdom"].value.sum() / s.value.sum())
audit["peak"] = wide.sum().idxmax()
Path("data/results.json").write_text(json.dumps(audit, indent=2, default=float))
db.close()
with (
    open("data/retail.db", "rb") as f,
    gzip.open("data/retail.db.gz", "wb", compresslevel=4) as g,
):
    shutil.copyfileobj(f, g)
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
orders = s.groupby(["month", "invoice"]).value.sum() / 100
counts = s.groupby("customer").invoice.nunique()
fig, axes = plt.subplots(4, 3, figsize=(20, 19), layout="constrained")


def plot(n, series, title, kind="barh"):
    ax = axes.flat[n]
    series.plot(
        kind=kind, ax=ax, color="#087e76", title=title, rot=45 if kind == "line" else 0
    )
    ax.set_xlabel("")
    ax.set_ylabel("")


plot(
    0,
    s.groupby("month").value.sum() / 100,
    "Gross sales (£) · final month partial",
    "line",
)
plot(1, orders.groupby(level=0).size(), "Orders · final month partial", "line")
plot(2, orders.groupby(level=0).mean(), "Average order (£)", "line")
plot(
    3,
    s.groupby("code").value.sum().nlargest(10).sort_values() / 100,
    "Leading codes (£)",
)
plot(
    4, s.groupby("code").qty.sum().nlargest(10).sort_values(), "Leading codes by units"
)
plot(5, s.groupby("country").value.sum().nlargest(8).sort_values() / 100, "Markets (£)")
plot(
    6,
    counts.clip(upper=10).value_counts().sort_index(),
    "Customers by orders (10 includes 10+)",
    "bar",
)
plot(7, d[d.qty < 0].groupby("month").value.sum() / -100, "Credits (£)", "line")
plot(
    8,
    s.groupby(pd.to_datetime(s.day).dt.day_of_week).value.sum() / 100,
    "Revenue (£) · Monday = 0",
    "bar",
)
plot(9, s.groupby("code").qty.sum().nsmallest(10), "Lowest unit volume (ties possible)")
sns.histplot(np.log10(orders[orders > 0]), ax=axes.flat[10], bins=45, color="#087e76")
axes.flat[10].set_title("Order distribution · log10 GBP")
sns.scatterplot(data=test, x="actual", y="estimate", alpha=0.25, ax=axes.flat[11])
axes.flat[11].set_title("Holdout · gross sales (£)")
fig.savefig(out / "analysis.png", dpi=135)
