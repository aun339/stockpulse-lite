import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BarChart,
  Bar,
  Legend,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  Activity,
  LayoutDashboard,
  Boxes,
  ReceiptText,
  TrendingUp,
  MessagesSquare,
  Download,
  Globe2,
  Users,
  ShoppingBag,
  Package,
  PoundSterling,
  Wallet,
  ArrowUpRight,
} from "lucide-react";
import "./style.css";

const api = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const num = (n) => n.toLocaleString("en-GB", { maximumFractionDigits: 0 });
const gbp = (n) =>
  "£" +
  n.toLocaleString("en-GB", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
const pages = ["Overview", "Products", "Transactions", "Forecast", "Assistant"];
const icons = [LayoutDashboard, Boxes, ReceiptText, TrendingUp, MessagesSquare];
const initial = { start: "2009-12-01", end: "2011-12-09", country: "" };
function useData(url) {
  const [result, set] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    fetch(api + url, { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then((data) => set({ url, data }))
      .catch((e) => {
        if (e.name !== "AbortError") set({ url, data: false });
      });
    return () => controller.abort();
  }, [url]);
  return result.url === url ? result.data : undefined;
}
function Status({ data }) {
  return (
    <p role="status">
      {data === false
        ? "Request failed. Check the API and date range."
        : "Loading retail data…"}
    </p>
  );
}
function Overview({ query, go }) {
  const d = useData("/summary?" + query);
  const [metric, change] = useState("revenue");
  if (!d) return <Status data={d} />;
  if (!d.series.length) return <p>No records for these filters.</p>;
  const cards = [
    ["Gross revenue", "£" + num(d.revenue), PoundSterling],
    ["Orders", num(d.orders), ShoppingBag],
    ["Units sold", num(d.units), Package],
    ["Avg. order", gbp(d.revenue / (d.orders || 1)), Wallet],
    ["Active buyers", num(d.customers), Users],
  ];
  return (
    <>
      <section className="cards">
        {cards.map(([label, v, I]) => (
          <article key={label}>
            <small>
              <I size={16} />
              {label}
            </small>
            <strong>{v}</strong>
          </article>
        ))}
      </section>
      <div className="grid">
        <article>
          <header>
            <h2>Sales trend</h2>
            <select
              aria-label="Trend metric"
              value={metric}
              onChange={(e) => change(e.target.value)}
            >
              <option value="revenue">Gross revenue</option>
              <option value="orders">Orders</option>
              <option value="aov">Average order value</option>
              <option value="credits">Credits</option>
            </select>
          </header>
          <ResponsiveContainer width="100%" height={245}>
            <AreaChart
              data={d.series}
              margin={{ top: 15, right: 14, left: 0, bottom: 0 }}
            >
              <defs>
                <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#0b9784" stopOpacity=".28" />
                  <stop offset="100%" stopColor="#0b9784" stopOpacity=".01" />
                </linearGradient>
              </defs>
              <CartesianGrid
                vertical={false}
                stroke="#e6ebef"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="month"
                axisLine={false}
                tickLine={false}
                minTickGap={22}
                tickFormatter={(s) =>
                  new Date(s + "-02").toLocaleString("en-GB", {
                    month: "short",
                    year: "2-digit",
                  })
                }
              />
              <YAxis
                width={64}
                axisLine={false}
                tickLine={false}
                tickFormatter={(n) =>
                  (metric === "orders" ? "" : "£") +
                  Intl.NumberFormat("en", { notation: "compact" }).format(n)
                }
              />
              <Tooltip
                formatter={(n) => (metric === "orders" ? num(n) : gbp(n))}
              />
              <Area
                dataKey={metric}
                type="linear"
                stroke="#008473"
                fill="url(#fill)"
                strokeWidth={3}
                dot={d.series.length === 1}
              />
            </AreaChart>
          </ResponsiveContainer>
          <small>
            Credits {gbp(d.credits)} · Net {gbp(d.revenue - d.credits)}
          </small>
        </article>
        <article>
          <header>
            <h2>Top markets</h2>
            <Globe2 size={19} />
          </header>
          {d.markets.slice(0, 6).map((x) => (
            <div className="market" key={x.country}>
              <header>
                {x.country}
                <b>£{num(x.revenue)}</b>
              </header>
              <div>
                <i
                  style={{
                    width: (x.revenue / d.markets[0].revenue) * 100 + "%",
                  }}
                />
              </div>
            </div>
          ))}
        </article>
        <article>
          <header>
            <h2>Leading products</h2>
            <button onClick={() => go(1)}>
              View all <ArrowUpRight size={15} />
            </button>
          </header>
          {d.top.slice(0, 5).map((x) => (
            <header className="row" key={x.code}>
              <span>{x.name.toLowerCase()}</span>
              <b>{gbp(x.revenue)}</b>
            </header>
          ))}
        </article>
        <article>
          <h2>Repeat buyers</h2>
          <strong>
            {d.customers
              ? ((100 * d.repeat) / d.customers).toFixed(1) + "%"
              : "—"}
          </strong>
          <p>
            {num(d.repeat)} of {num(d.customers)} identified buyers ordered more
            than once.
          </p>
          <small>
            Orders without a customer ID are excluded from this comparison.
          </small>
        </article>
        <article>
          <h2>Order values</h2>
          <p>
            Half of orders were at or below{" "}
            <b>{d.median == null ? "—" : gbp(d.median)}</b>. The 90th percentile
            was <b>{d.p90 == null ? "—" : gbp(d.p90)}</b>.
          </p>
          <small>
            Positive invoices only. Select Average order value in the sales
            chart to compare months.
          </small>
        </article>
        <article>
          <h2>Market concentration</h2>
          <strong>
            {d.revenue
              ? ((100 * d.markets[0].revenue) / d.revenue).toFixed(1) + "%"
              : "—"}
          </strong>
          <p>{d.markets[0]?.country || "No sales"} · share of gross sales</p>
        </article>
      </div>
    </>
  );
}
function ProductHistory({ item, query }) {
  const rows = useData(
    "/history?" + query + "&code=" + encodeURIComponent(item.code),
  );
  const [metric, set] = useState("revenue");
  if (!rows) return <Status data={rows} />;
  const peak = rows.reduce((a, b) => (a[metric] > b[metric] ? a : b));
  return (
    <section className="history">
      <header>
        <h2>
          {item.code} · {item.name}
        </h2>
        <select
          aria-label="Product metric"
          value={metric}
          onChange={(e) => set(e.target.value)}
        >
          <option value="revenue">Gross sales and credits</option>
          <option value="units">Units sold</option>
        </select>
      </header>
      <ResponsiveContainer width="100%" height={218}>
        <BarChart data={rows}>
          <CartesianGrid vertical={false} stroke="#e0e8e8" />
          <XAxis dataKey="month" minTickGap={22} />
          <YAxis
            width={70}
            tickFormatter={(n) => (metric === "units" ? "" : "£") + num(n)}
          />
          <Tooltip formatter={(n) => (metric === "units" ? num(n) : gbp(n))} />
          <Legend />
          <Bar
            dataKey={metric}
            name={metric === "units" ? "Units" : "Gross sales"}
            fill="#008473"
          />
          {metric === "revenue" && (
            <Bar dataKey="credits" name="Credits" fill="#cf663a" />
          )}
        </BarChart>
      </ResponsiveContainer>
      <p>
        Peak month <b>{peak.month}</b> ·{" "}
        {metric === "units" ? num(peak.units) + " units" : gbp(peak.revenue)}.
        Net sales for the selected period <b>{gbp(item.net)}</b>.
      </p>
      <small>
        {item.credits >= item.revenue
          ? "Credits equal or exceed sales. Check for reversed invoices before treating volume as demand."
          : "A zero month means no recorded sales. Check availability before drawing conclusions about demand."}
      </small>
    </section>
  );
}
function Browser({ query, products }) {
  const [selection, pick] = useState(null);
  const [q, search] = useState(""),
    [sort, order] = useState(products ? "revenue" : "day"),
    [asc, flip] = useState(false),
    [page, turn] = useState(0),
    [watch, toggle] = useState(false);
  const url = products
    ? "/products?" + query + "&watch=" + watch
    : "/transactions?" +
      query +
      "&" +
      new URLSearchParams({ page, q, asc, sort });
  const data = useData(url);
  const rows =
    products && data
      ? data
          .filter((x) =>
            (x.name + " " + x.code).toLowerCase().includes(q.toLowerCase()),
          )
          .sort(
            (a, b) =>
              (asc ? 1 : -1) *
              (typeof a[sort] === "number"
                ? a[sort] - b[sort]
                : a[sort].localeCompare(b[sort])),
          )
          .slice(page * 50, page * 50 + 51)
      : data;
  const keys = products
    ? ["code", "name", "units", "revenue", "credits", "net"]
    : ["day", "invoice", "code", "name", "country", "qty", "value"];
  return (
    <article>
      <header>
        <input
          placeholder="Search by name or code"
          value={q}
          onChange={(e) => {
            search(e.target.value);
            turn(0);
          }}
        />
        {products && (
          <>
            <label>
              <input
                type="checkbox"
                checked={watch}
                onChange={() => {
                  toggle(!watch);
                  turn(0);
                }}
              />{" "}
              Watchlist · ≤5 units
            </label>
            <a href={api + url + "&download=true"}>
              <Download size={16} /> Export{" "}
              {watch ? "watchlist" : "all products"}
            </a>
          </>
        )}
      </header>
      {products && rows?.length > 0 && (
        <>
          <small>Select a product code to explore monthly performance.</small>
          <ProductHistory
            item={rows.find((x) => x.code === selection) || rows[0]}
            query={query}
          />
        </>
      )}
      {!data ? (
        <Status data={data} />
      ) : (
        <>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {keys.map((k) => (
                    <th key={k}>
                      <button
                        disabled={!products && ["name", "country"].includes(k)}
                        onClick={() => {
                          flip(sort === k ? !asc : false);
                          order(k);
                          turn(0);
                        }}
                      >
                        {k}
                        {sort === k ? (asc ? " ↑" : " ↓") : ""}
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.slice(0, 50).map((x, i) => (
                  <tr key={i}>
                    {keys.map((k) => (
                      <td key={k}>
                        {k === "value" ? (
                          gbp(x.amount)
                        ) : ["revenue", "credits", "net"].includes(k) ? (
                          gbp(x[k])
                        ) : products && k === "code" ? (
                          <button className="sku" onClick={() => pick(x.code)}>
                            {x.code}
                          </button>
                        ) : (
                          x[k]
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <header>
            <button disabled={!page} onClick={() => turn(page - 1)}>
              Previous
            </button>
            {rows.length ? "Page " + (page + 1) : "No matches"}
            <button disabled={rows.length <= 50} onClick={() => turn(page + 1)}>
              Next
            </button>
          </header>
        </>
      )}
    </article>
  );
}
function Forecast({ options: o }) {
  const [code, set] = useState("22423"),
    r = useData("/forecast?code=" + encodeURIComponent(code));
  return (
    <article>
      <h2>December 2011 · all markets</h2>
      <p>
        One month ahead from November 2011. The partial December records are
        excluded.
      </p>
      <select
        aria-label="Product"
        value={code}
        onChange={(e) => set(e.target.value)}
      >
        {o.products.map((x) => (
          <option key={x.code} value={x.code}>
            {x.code} · {x.name}
          </option>
        ))}
      </select>
      {r ? (
        <>
          <strong>{gbp(r.estimate)}</strong>Estimated gross sales
          <p>
            Previous month {gbp(r.last)} · Three-month mean {gbp(r.mean3)}
          </p>
        </>
      ) : (
        <Status data={r} />
      )}
      <h2>Rolling one-month evaluation · June–November 2011</h2>
      {["linear", "baseline"].map((k) => (
        <p key={k}>
          {k === "linear" ? "Linear regression" : "Previous month"} · MAE{" "}
          {gbp(o.stats[k].MAE)} · RMSE {gbp(o.stats[k].RMSE)} · R²{" "}
          {o.stats[k].R2.toFixed(3)}
        </p>
      ))}
      <small>
        The baseline wins on absolute error. Regression reduces squared error.
        Individual estimates can miss seasonal spikes or discontinued lines.
      </small>
    </article>
  );
}
function Answer({ url }) {
  const d = useData(url);
  return d ? (
    <article>
      <p>{d.answer}</p>
      <small>
        {d.url ? (
          <a href={d.url} target="_blank" rel="noreferrer">
            {d.source} ↗
          </a>
        ) : (
          d.source
        )}
      </small>
    </article>
  ) : (
    <Status data={d} />
  );
}
function Chat({ query }) {
  const [q, set] = useState(""),
    [sent, send] = useState("");
  return (
    <>
      <article>
        <h2>Ask about your sales or retail metrics</h2>
        <p>
          Sales questions use the active filters. “This quarter” runs from the
          start of the quarter through the selected end date. “Last month” means
          the preceding calendar month. Guidance uses a local reference library.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(q.trim());
          }}
        >
          <input
            required
            minLength="2"
            maxLength="350"
            placeholder="Ask a question"
            value={q}
            onChange={(e) => set(e.target.value)}
          />
          <button className="primary">Ask</button>
        </form>
        <header>
          {[
            "Which products generated the most revenue this quarter?",
            "How many orders?",
            "What is inventory turnover?",
            "Purchase frequency",
          ].map((x) => (
            <button
              key={x}
              onClick={() => {
                set(x);
                send(x);
              }}
            >
              {x}
            </button>
          ))}
        </header>
      </article>
      {sent && (
        <Answer url={"/ask?" + query + "&q=" + encodeURIComponent(sent)} />
      )}
    </>
  );
}
function App() {
  const [page, go] = useState(0),
    [f, set] = useState(initial),
    o = useData("/options"),
    query = new URLSearchParams(f).toString();
  return (
    <>
      <aside>
        <h1>
          <Activity />
          StockPulse <em>LITE</em>
        </h1>
        <nav>
          {pages.map((name, i) => {
            const I = icons[i];
            return (
              <button
                key={name}
                className={i === page ? "selected" : ""}
                onClick={() => go(i)}
              >
                <I size={19} />
                {name}
              </button>
            );
          })}
        </nav>
        <footer>
          ONLINE RETAIL II
          <br />
          Dec 2009 – Dec 2011
        </footer>
      </aside>
      <main>
        <small className="eyebrow">RETAIL INTELLIGENCE</small>
        <h1>{pages[page]}</h1>
        {!o ? (
          <Status data={o} />
        ) : (
          <>
            {page !== 3 && (
              <div className="filters">
                <select
                  aria-label="Market"
                  value={f.country}
                  onChange={(e) => set({ ...f, country: e.target.value })}
                >
                  <option value="">All markets</option>
                  {o.countries.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
                {["start", "end"].map((k) => (
                  <input
                    key={k}
                    aria-label={k}
                    type="date"
                    min={initial.start}
                    max={initial.end}
                    value={f[k]}
                    onChange={(e) => set({ ...f, [k]: e.target.value })}
                  />
                ))}
                <button onClick={() => set(initial)}>Reset</button>
              </div>
            )}
            {
              [
                <Overview query={query} go={go} />,
                <Browser key={"p" + query} query={query} products />,
                <Browser key={query} query={query} />,
                <Forecast options={o} />,
                <Chat query={query} />,
              ][page]
            }
          </>
        )}
        <p className="note">
          GBP · December 2011 ends on the 9th. Gross sales include service
          lines. Product rankings use codes starting with a digit.
        </p>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
