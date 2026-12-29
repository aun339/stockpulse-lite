import unittest
from fastapi.testclient import TestClient
from main import app,stats
c=TestClient(app)
class Checks(unittest.TestCase):
    def test_totals(self):
        r=c.get('/summary').json()
        print(r['customers'],r['repeat'],r['top'][0])
        self.assertEqual(r['orders'],stats['orders'])
        self.assertAlmostEqual(r['revenue']-r['credits'],stats['net'])
        self.assertEqual(r['top'][0]['code'],'22423')
    def test_filters(self):
        self.assertEqual(c.get('/summary?start=2012-01-01').status_code,422)
        self.assertEqual(c.get('/summary?country=UnknownMarket').json()['orders'],0)
        self.assertEqual(c.get('/transactions?q=489434&start=2009-12-01&end=2009-12-01').json()[0]['invoice'],'489434')
        self.assertEqual(c.get('/transactions?sort=bogus').status_code,422)
        self.assertIn('Gross GBP',c.get('/products?watch=true&download=true').text)
    def test_forecast_and_chat(self):
        self.assertGreaterEqual(c.get('/forecast?code=22423').json()['estimate'],0)
        self.assertIn('Shopify',c.get('/ask?q=purchase+frequency').json()['source'])
        self.assertIn('CAKESTAND',c.get('/ask?q=top+products').json()['answer'])
        self.assertEqual(c.get('/ask?q=xyz').json()['source'],'No match')
