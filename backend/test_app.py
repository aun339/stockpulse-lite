import unittest
from fastapi.testclient import TestClient
from main import app, stats

c = TestClient(app)


class Checks(unittest.TestCase):
    def test_totals(self):
        r = c.get("/summary").json()
        print(r["customers"], r["repeat"], r["top"][0])
        self.assertEqual(r["orders"], stats["orders"])
        self.assertAlmostEqual(r["revenue"] - r["credits"], stats["net"])
        self.assertEqual(r["top"][0]["code"], "22423")

    def test_filters(self):
        self.assertEqual(c.get("/summary?start=2012-01-01").status_code, 422)
        self.assertEqual(c.get("/summary?country=UnknownMarket").json()["orders"], 0)
        self.assertEqual(
            c.get("/transactions?q=489434&start=2009-12-01&end=2009-12-01").json()[0][
                "invoice"
            ],
            "489434",
        )
        self.assertEqual(c.get("/transactions?sort=bogus").status_code, 422)
        self.assertIn("Gross GBP", c.get("/products?watch=true&download=true").text)

    def test_forecast_and_chat(self):
        self.assertGreaterEqual(c.get("/forecast?code=22423").json()["estimate"], 0)
        self.assertIn("Shopify", c.get("/ask?q=purchase+frequency").json()["source"])
        self.assertIn("CAKESTAND", c.get("/ask?q=top+products").json()["answer"])
        self.assertEqual(c.get("/ask?q=xyz").json()["source"], "No match")

    def test_credits_and_seasonality(self):
        rows = c.get("/products").json()
        unusual = next(x for x in rows if x["code"] == "23843")
        self.assertEqual(unusual["net"], 0)
        self.assertEqual(unusual["credits"], 168469.60)
        history = c.get("/history?code=22086").json()
        self.assertEqual(len(history), 25)
        self.assertEqual(max(history, key=lambda x: x["units"])["month"], "2011-11")
        self.assertEqual(history[2]["units"], 0)
        watch = c.get("/products?watch=true").json()
        self.assertTrue(watch and all(1 <= x["units"] <= 5 for x in watch))

    def test_customer_stats_and_filters(self):
        summary = c.get("/summary").json()
        self.assertEqual((summary["median"], summary["p90"]), (302.22, 929.4))
        self.assertEqual(summary["repeat"], 4255)
        self.assertEqual(summary["customers"], 5878)
        self.assertEqual(c.get("/summary?start=2009-01-01").status_code, 422)
        data = c.get("/summary?country=France&start=2011-11-01&end=2011-11-30").json()
        self.assertEqual(data["markets"][0]["country"], "France")
        self.assertEqual(len(data["series"]), 1)
        self.assertAlmostEqual(
            data["series"][0]["aov"], data["revenue"] / data["orders"], places=2
        )

    def test_retrieval_and_periods(self):
        def ask(q):
            return c.get("/ask", params=dict(q=q)).json()

        result = ask("Which products generated the most revenue this quarter?")
        self.assertIn("2011-10-01 to 2011-12-09", result["source"])
        self.assertIn("PAPER CRAFT", result["answer"])
        self.assertIn("1,503,866.78", ask("What were sales last month?")["answer"])
        self.assertIn("2011-07-01", ask("top products Q3 2011")["source"])
        self.assertIn("no product costs", ask("How much profit did we make?")["answer"])
        self.assertIn(
            "reorder-point", ask("How do I prevent running out of stock?")["url"]
        )
        self.assertEqual(ask("What is the weather?")["source"], "No match")
