import csv, gzip, io, json, os, re, shutil, sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Response, Query
from fastapi.middleware.cors import CORSMiddleware
from assistant import chain

app=FastAPI(title='StockPulse Lite')
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('FRONTEND_URL','http://localhost:5173,http://127.0.0.1:5173').split(','),allow_methods=['GET'])
path=Path('data/retail.db')
if not path.exists():
    with gzip.open(str(path)+'.gz') as src, open('data/loading','wb') as dest:
        shutil.copyfileobj(src,dest)
    Path('data/loading').replace(path)
stats=json.loads(Path('data/results.json').read_text())
def sql(stmt,args=()):
    with closing(sqlite3.connect('file:data/retail.db?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute(stmt,args)]

def filters(start:date=date(2009,12,1),end:date=date(2011,12,9),country:str=''):
    if start>end:raise HTTPException(422,'Start must precede end')
    return (str(start),str(end),country)
def where(f):
    return ' FROM lines WHERE day BETWEEN ? AND ?'+(' AND country=?' if f[2] else '')
def args(f):return f if f[2] else f[:2]

@app.get('/health')
def health():return {'ok':True}

@app.get('/options')
@lru_cache
def options():
    return dict(countries=[x['country'] for x in sql('SELECT DISTINCT country FROM lines ORDER BY country')],
                products=sql("SELECT code,name FROM forecast JOIN products USING(code) WHERE code GLOB '[0-9]*' ORDER BY name"),stats=stats)

@app.get('/forecast')
def forecast(code:str):
    rows=sql('SELECT * FROM forecast JOIN products USING(code) WHERE code=?',[code])
    if not rows:raise HTTPException(404,'No history')
    return rows[0]

@lru_cache(24)
def rankings(f):
    return sql("""SELECT code,name,units,revenue FROM
        (SELECT code,sum(qty) units,sum(value)/100.0 revenue"""+where(f)+"""
        AND qty>0 AND code GLOB '[0-9]*' GROUP BY code)
        JOIN products USING(code) ORDER BY revenue DESC""",args(f))

@app.get('/products')
def products(f=Depends(filters),watch:bool=False,download:bool=False):
    rows=[r for r in rankings(f) if not watch or r['units']<=5]
    if not download:return rows
    buf=io.StringIO()
    writer=csv.writer(buf)
    writer.writerow(['Code','Product','Units','Gross GBP'])
    for r in rows:
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in r.values()])
    return Response(buf.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=products.csv'})

@app.get('/transactions')
def transactions(f=Depends(filters),q:str='',page:int=Query(0,ge=0),sort:str='day',asc:bool=False):
    if sort not in ['day','invoice','value','qty','code']: raise HTTPException(422,'Unknown column')
    return sql("""SELECT day,invoice,code,name,qty,value/100.0 amount,country FROM lines JOIN products USING(code)
    WHERE """+where(f).split('WHERE ')[1]+""" AND (invoice LIKE ? OR code LIKE ? OR name LIKE ?) ORDER BY """
    +sort+(' ASC' if asc else ' DESC')+',lines.rowid LIMIT 51 OFFSET ?',(*args(f),*(['%'+q+'%']*3),page*50))

@app.get('/summary')
@lru_cache(32)
def summary(f=Depends(filters)):
    def read(fields,tail=''):return sql('SELECT '+fields+where(f)+tail,args(f))
    metrics="""sum(max(value,0))/100.0 revenue,count(DISTINCT CASE WHEN qty>0 THEN invoice END) orders,
        sum(max(qty,0)) units,-sum(min(value,0))/100.0 credits"""
    series=read('substr(day,1,7) month,'+metrics,' GROUP BY month ORDER BY month')
    customers=read('customer,count(distinct invoice) n',' AND qty>0 AND customer IS NOT NULL GROUP BY customer')
    markets=read('country,sum(value)/100.0 revenue',' AND qty>0 GROUP BY country ORDER BY revenue DESC')
    totals={k:sum(x[k] for x in series) for k in ['revenue','units','credits']}
    totals['orders']=read('count(distinct invoice) n',' AND qty>0')[0]['n']
    return dict(**totals,customers=len(customers),repeat=sum(r['n']>1 for r in customers),
                series=series,markets=markets,top=rankings(f)[:8])

@app.get('/ask')
def ask(q:str=Query(min_length=2,max_length=350),f=Depends(filters)):
    t=q.lower()
    quarter=re.search(r'\bq([1-4])\s*(2010|2011)\b',t)
    if quarter:
        import calendar
        last=int(quarter[1])*3
        year=int(quarter[2])
        f=(str(date(year,last-2,1)),str(date(year,last,calendar.monthrange(year,last)[1])),f[2])
        if f[1]>stats['end']:
            return dict(answer='This quarter is incomplete. Choose a date range ending by 9 December 2011.',source='Dataset coverage')
        t=t.replace(quarter[0],'')
    if re.search(r'\b(19|20)\d\d\b|last month|this quarter|last year|yesterday|today|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b',t):
        return dict(answer='Choose the dates and market in the filters, then ask without dates. The archive ends on 9 December 2011.',source='Dataset coverage')
    if re.search('top|highest|most|best.sell|leading|how many|how much|total|our revenue',t):
        d=summary(f)
        if not d['orders']:a='No sales in this selection.'
        elif 'countr' in t or 'market' in t:
            a=', '.join(f"{r['country']} £{r['revenue']:,.2f}" for r in d['markets'][:5])
        elif 'product' in t or 'item' in t:
            a='Top by gross sales: '+', '.join(f"{r['name']} £{r['revenue']:,.2f}" for r in d['top'][:5])
        else:a=f"Gross £{d['revenue']:,.2f}, net £{d['revenue']-d['credits']:,.2f}, {d['orders']:,} orders, {d['units']:,} units, {d['customers']:,} identified customers."
        return dict(answer=a,source=f"Online Retail II · {f[0]} to {f[1]} · {f[2] or 'All markets'}")
    return chain.invoke(q)

