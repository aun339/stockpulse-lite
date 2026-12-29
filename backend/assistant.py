"""Local, extractive RAG over curated passages with concept aliases."""
import hashlib,re
import faiss
import numpy as np
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

notes=[
('order value aov basket','Average order value divides positive sales by distinct sale invoices. Credits are separate, so this is gross spend per order.','StockPulse • KPI dictionary'),
('net gross revenue sales returns cancellations credits','Gross sales sum positive quantities times prices. Subtract negative-line credits once for net revenue. A C invoice denotes cancellation.','StockPulse • cleaning rules / UCI Online Retail II, DOI 10.24432/C5CG6D'),
('purchase frequency repeat customer retention loyalty','Divide identified orders by distinct buyers in the same window for purchase frequency. Compare returning buyers across equal periods before testing a follow-up campaign.','Shopify • 25 Key Ecommerce Metrics, p. 12 + StockPulse operations guide'),
('inventory turnover stock cogs','Inventory turnover uses cost of goods sold divided by average inventory at cost. Neither input is available here. Obtain cost and stock records first.','StockPulse • inventory guide'),
('reorder replenish safety stock lead inventory','Estimate expected units sold during supplier lead time and add safety stock. Check on-hand units and open orders before replenishing. Sales alone cannot establish availability.','StockPulse • replenishment guide'),
('pricing margin profit discount','Compare prices across similar periods and monitor units and revenue together. Check unit costs and fees before discounting. Revenue alone cannot measure profit.','StockPulse • pricing guide'),
('slow moving watchlist weak products','The watchlist flags observed numeric-leading codes with at most five units sold in the selected window. Check launch date, seasonality and stockouts before acting.','StockPulse • product rules'),
('forecast prediction predict accuracy regression','The estimate uses three prior months and calendar features. Compare with last month and expect larger errors for volatile codes. December 2011 is incomplete and omitted from training.','StockPulse • model card')]
docs=[Document(page_content=b,metadata={'source':c,'tags':a}) for a,b,c in notes]
def embed(sentence):
    v=np.zeros(2048,dtype='float32')
    for term in re.findall('[a-z]+',sentence.lower()):
        if term in 'what is are the of a an i how to do can my you for in and'.split(): continue
        term=term.rstrip('s')
        if term:
            v[int(hashlib.sha256(term.encode()).hexdigest()[:6],16)%len(v)]=1
    return v/max(np.linalg.norm(v),1)
index=faiss.IndexFlatIP(2048)
index.add(np.stack([embed(d.metadata['tags']) for d in docs]))
def retrieve(q):
    score,ids=index.search(embed(q)[None,:],1)
    return docs[ids[0,0]] if score[0,0]>.15 else None
def compose(doc):
    if not doc:return {'answer':'No supported evidence. Try average order value, pricing, inventory turnover or top products.','source':'No match'}
    return dict(answer=doc.page_content,source=doc.metadata['source'])
chain=RunnableLambda(retrieve)|RunnableLambda(compose)

