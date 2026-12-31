import sys;sys.dont_write_bytecode=True
import numpy as np,pandas as pd,pickle
from multiprocessing import Pool
from model import *
QS=list(pd.period_range('2012Q1','2026Q3',freq='Q'))
VAR={'main':dict(cols=FULL),'no_pharma':dict(cols=tuple(c for c in FULL if c!='pharma')),'levels':dict(cols=FULL,kind='level'),'one_factor':dict(cols=FULL,factors=1),'small':dict(cols=('ip_de','ici','serv','cons'),factors=1),'my_first':dict(cols=FULL,iar=True)}
def day(q,v):
    e=q.to_timestamp(how='end').normalize()
    return {'A':(q.asfreq('M',how='start')).to_timestamp(how='end').normalize(),'B':e,'C':e+pd.Timedelta(days=44)}[v]
def bridge(q,d):
    """One-line rival: Danish growth on euro area growth, once the euro area figure is out."""
    y=cut(transform('diff')[['ip']],gq[['gdp','gdp_ea']],d)[1];z=y[(y.index<'2020Q1')|(y.index>'2020Q4')].dropna();b=np.polyfit(z.gdp_ea,z.gdp,1)
    x=y.gdp_ea.get(q,np.nan);return b[1]+b[0]*(x if x==x else z.gdp_ea.mean())
def bench(q,d):
    y=cut(transform('diff')[['ip']],gq[['gdp']],d)[1]['gdp'].dropna();h=(q-y.index[-1]).n
    z=y[(y.index<'2020Q1')|(y.index>'2020Q4')];p=z.index
    pair=[(y[a-1],y[a]) for a in p if (a-1) in z.index];X=np.array(pair);b=np.polyfit(X[:,0],X[:,1],1);f=y.iloc[-1]
    for _ in range(h): f=b[1]+b[0]*f
    return z.mean(),f
def one(a):
    name,q=a;out=[];par=None
    for v in 'ABC':
        d=day(q,v)
        try: m,se,par=nowcast(day=d,target=q,params=par,**VAR[name])
        except Exception as e: m=np.nan;print(name,q,v,repr(e)[:150],flush=True)
        mean,ar=bench(q,d);out.append((name,q,v,m,mean,ar,gq['gdp'][q],bridge(q,d),getattr(par,'steps',-1)))
    return out
if __name__=='__main__':
    with Pool(2) as p: r=[x for y in p.imap(one,[(n,q) for n in VAR for q in QS],chunksize=4) for x in y]
    R=pd.DataFrame(r,columns=['model','q','v','dfm','mean','ar','y','bridge','steps']);R.to_pickle('bt.pkl')
    rm=lambda e:np.sqrt((e**2).mean())
    P={'2012-2019':lambda q:q.year<=2019,'2020':lambda q:q.year==2020,'2021-2026':lambda q:q.year>=2021,'2023-2026':lambda q:q.year>=2023}
    for n,f in P.items():
        print('\n',n,'quarters:',sum(map(f,QS)))
        for v in 'ABC':
            s=R[(R.v==v)&R.q.map(f)];g=s[s.model=='main']
            print('  ',{'A':'1 month in   ','B':'quarter end  ','C':'before release'}[v],'average %.2f  AR %.2f  euro-line %.2f |'%(rm(g['mean']-g.y),rm(g.ar-g.y),rm(g.bridge-g.y)),'  '.join('%s %.2f'%(m,rm(s[s.model==m].dfm-s[s.model==m].y)) for m in VAR))
    print('\nestimates that stopped before 10 steps:',R[R.v=='A'].groupby('model').steps.apply(lambda s:int((s<10).sum())).to_dict(),'median steps',R[R.v=='A'].groupby('model').steps.median().to_dict())
