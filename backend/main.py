import statistics, calendar, csv, gzip, io, json, os, re, shutil, sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Response, Query
from fastapi.middleware.cors import CORSMiddleware
from assistant import chain

app = FastAPI(title="StockPulse Lite")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "FRONTEND_URL", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(","),
    allow_methods=["GET"],
)
path = Path("data/retail.db")
if not path.exists():
    with gzip.open(str(path) + ".gz") as src, open("data/loading", "wb") as dest:
        shutil.copyfileobj(src, dest)
    Path("data/loading").replace(path)
stats = json.loads(Path("data/results.json").read_text())


def sql(stmt, args=()):
    with closing(sqlite3.connect("file:data/retail.db?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute(stmt, args)]


def filters(
    start: date = date(2009, 12, 1), end: date = date(2011, 12, 9), country: str = ""
):
    if start > end:
        raise HTTPException(422, "Start must precede end")
    if str(start) < stats["start"] or str(end) > stats["end"]:
        raise HTTPException(422, "Date outside dataset")
    return (str(start), str(end), country)


def where(f):
    return " FROM lines WHERE day BETWEEN ? AND ?" + (" AND country=?" if f[2] else "")


def args(f):
    return f if f[2] else f[:2]


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/options")
@lru_cache
def options():
    return dict(
        countries=[
            x["country"]
            for x in sql("SELECT DISTINCT country FROM lines ORDER BY country")
        ],
        products=sql(
            "SELECT code,name FROM forecast JOIN products USING(code) WHERE code GLOB '[0-9]*' ORDER BY name"
        ),
        stats=stats,
    )


@app.get("/forecast")
def forecast(code: str):
    rows = sql("SELECT * FROM forecast JOIN products USING(code) WHERE code=?", [code])
    if not rows:
        raise HTTPException(404, "No history")
    return rows[0]


@lru_cache(24)
def rankings(f):
    if f == (stats["start"], stats["end"], ""):
        sub = "SELECT * FROM catalog"
        params = ()
    else:
        sub = (
            """SELECT code,sum(max(qty,0)) units,sum(max(value,0))/100.0 revenue,
            -sum(min(value,0))/100.0 credits"""
            + where(f)
            + """
            AND code GLOB '[0-9]*' GROUP BY code HAVING sum(max(qty,0))>0"""
        )
        params = args(f)
    return sql(
        "SELECT code,name,units,revenue,credits,round(revenue-credits,2) net FROM ("
        + sub
        + ") JOIN products USING(code) ORDER BY revenue DESC,code",
        params,
    )


@app.get("/history")
def history(code: str, f=Depends(filters)):
    rows = sql(
        """SELECT substr(day,1,7) month,sum(max(qty,0)) units,
        sum(max(value,0))/100.0 revenue,-sum(min(value,0))/100.0 credits"""
        + where(f)
        + " AND code=? GROUP BY month ORDER BY month",
        (*args(f), code),
    )
    data = {r["month"]: r for r in rows}
    months = []
    year, month = map(int, f[0][:7].split("-"))
    while f"{year:04}-{month:02}" <= f[1][:7]:
        key = f"{year:04}-{month:02}"
        months.append(data.get(key, dict(month=key, units=0, revenue=0, credits=0)))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


@app.get("/products")
def products(f=Depends(filters), watch: bool = False, download: bool = False):
    rows = [r for r in rankings(f) if not watch or r["units"] <= 5]
    if not download:
        return rows
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Code", "Product", "Units", "Gross GBP", "Credits GBP", "Net GBP"])
    for r in rows:
        writer.writerow(
            [
                "'" + v
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                else v
                for v in r.values()
            ]
        )
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=products.csv"},
    )


@app.get("/transactions")
def transactions(
    f=Depends(filters),
    q: str = "",
    page: int = Query(0, ge=0),
    sort: str = "day",
    asc: bool = False,
):
    if sort not in ["day", "invoice", "value", "qty", "code"]:
        raise HTTPException(422, "Unknown column")
    if not q and sort == "day":
        direction = "ASC" if asc else "DESC"
        return sql(
            "SELECT day,invoice,code,name,qty,value/100.0 amount,country FROM (SELECT *"
            + where(f)
            + f" ORDER BY day {direction},rowid {direction} LIMIT 51 OFFSET ?) JOIN products USING(code)",
            (*args(f), page * 50),
        )
    return sql(
        """SELECT day,invoice,code,name,qty,value/100.0 amount,country FROM lines JOIN products USING(code)
    WHERE """
        + where(f).split("WHERE ")[1]
        + """ AND (invoice LIKE ? OR code LIKE ? OR name LIKE ?) ORDER BY """
        + sort
        + (" ASC" if asc else " DESC")
        + ",lines.rowid LIMIT 51 OFFSET ?",
        (*args(f), *(["%" + q + "%"] * 3), page * 50),
    )


@app.get("/summary")
@lru_cache(32)
def summary(f=Depends(filters)):
    def read(fields, tail=""):
        return sql(
            "SELECT " + fields + where(f).replace("FROM lines", "FROM invoices") + tail,
            args(f),
        )

    metrics = """sum(max(value,0))/100.0 revenue,count(DISTINCT CASE WHEN qty>0 THEN invoice END) orders,
        sum(max(qty,0)) units,-sum(min(value,0))/100.0 credits"""
    series = read("substr(day,1,7) month," + metrics, " GROUP BY month ORDER BY month")
    for item in series:
        item["aov"] = (
            round(item["revenue"] / item["orders"], 2) if item["orders"] else None
        )
    amounts = [r["value"] / 100 for r in read("value", " AND qty>0 ORDER BY value")]
    median = statistics.median(amounts) if amounts else None
    p90 = amounts[(9 * len(amounts) - 1) // 10] if amounts else None
    customers = read(
        "customer,count(distinct invoice) n",
        " AND qty>0 AND customer IS NOT NULL GROUP BY customer",
    )
    markets = read(
        "country,sum(value)/100.0 revenue",
        " AND qty>0 GROUP BY country ORDER BY revenue DESC",
    )
    totals = {k: sum(x[k] for x in series) for k in ["revenue", "units", "credits"]}
    totals["orders"] = read("count(distinct invoice) n", " AND qty>0")[0]["n"]
    return dict(
        **totals,
        median=median,
        p90=p90,
        customers=len(customers),
        repeat=sum(r["n"] > 1 for r in customers),
        series=series,
        markets=markets,
        top=rankings(f)[:8],
    )


@app.get("/ask")
def ask(q: str = Query(min_length=2, max_length=350), f=Depends(filters)):
    t = q.lower()
    if "this quarter" in t or "last month" in t:
        anchor = date.fromisoformat(f[1])
        if "this quarter" in t:
            begin = anchor.replace(month=((anchor.month - 1) // 3) * 3 + 1, day=1)
            t = t.replace("this quarter", "")
        else:
            anchor = date.fromordinal(anchor.replace(day=1).toordinal() - 1)
            begin = anchor.replace(day=1)
            t = t.replace("last month", "")
        if str(begin) < stats["start"]:
            return dict(
                answer="No earlier full period is available.", source="Dataset coverage"
            )
        f = (str(begin), str(anchor), f[2])
    quarter = re.search(r"\bq([1-4])\s*(2010|2011)\b", t)
    if quarter:
        last = int(quarter[1]) * 3
        year = int(quarter[2])
        f = (
            str(date(year, last - 2, 1)),
            str(date(year, last, calendar.monthrange(year, last)[1])),
            f[2],
        )
        if f[1] > stats["end"]:
            return dict(
                answer="This quarter is incomplete. Choose a date range ending by 9 December 2011.",
                source="Dataset coverage",
            )
        t = t.replace(quarter[0], "")
    if re.search(
        r"\b(19|20)\d\d\b|last month|this quarter|last year|yesterday|today|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b",
        t,
    ):
        return dict(
            answer="Choose the dates and market in the filters, then ask without dates. The archive ends on 9 December 2011.",
            source="Dataset coverage",
        )
    if re.search("profit|margin|inventory|stock level|stock on hand|cost of goods", t):
        answer = chain.invoke(q)
        if re.search("profit|margin|stock level|stock on hand|how much inventory", t):
            answer["answer"] = (
                "This dataset has no product costs or stock balances. "
                + answer["answer"]
            )
        return answer
    if (
        re.search(
            "top|highest|most|best.sell|leading|how many|how much|total|our |generated|which |what were|what was|show me|lowest|least",
            t,
        )
        or "last month" in q.lower()
        or "this quarter" in q.lower()
        or quarter
    ):
        for market in sorted(options()["countries"], key=len, reverse=True):
            if re.search(r"\b" + re.escape(market.lower()) + r"\b", t):
                f = (f[0], f[1], market)
                break
        d = summary(f)
        if not d["series"]:
            a = "No records in this selection."
        elif "average order" in t or "aov" in t:
            a = (
                f"Average order value £{d['revenue'] / d['orders']:,.2f}."
                if d["orders"]
                else "No sale invoices."
            )
        elif "repeat" in t or "returning" in t:
            a = f"{d['repeat']:,} repeat buyers out of {d['customers']:,} identified buyers."
        elif "countr" in t or "market" in t:
            a = "Top markets by gross sales: " + ", ".join(
                f"{r['country']} £{r['revenue']:,.2f}" for r in d["markets"][:5]
            )
        elif "product" in t or "item" in t or "best sell" in t:
            metric = (
                "units"
                if re.search("unit|quantity|volume|best.sell", t)
                else ("net" if "net" in t else "revenue")
            )
            low = bool(re.search("least|lowest", t))
            ranked = sorted(rankings(f), key=lambda r: r[metric], reverse=not low)[:5]
            label = {
                "units": "units sold",
                "net": "net sales",
                "revenue": "gross sales",
            }[metric]
            a = (
                ("Lowest" if low else "Top")
                + " by "
                + label
                + ": "
                + ", ".join(
                    r["name"]
                    + " "
                    + (f"{r[metric]:,}" if metric == "units" else f"£{r[metric]:,.2f}")
                    for r in ranked
                )
            )
            if not ranked:
                a = "No merchandise sales in this selection."
        else:
            a = f"Gross £{d['revenue']:,.2f}, credits £{d['credits']:,.2f}, net £{d['revenue'] - d['credits']:,.2f}, {d['orders']:,} orders, {d['units']:,} units, {d['customers']:,} identified customers."
        return dict(
            answer=a,
            source=f"Online Retail II · {f[0]} to {f[1]} · {f[2] or 'All markets'}",
            url="https://doi.org/10.24432/C5CG6D",
        )
    return chain.invoke(q)
