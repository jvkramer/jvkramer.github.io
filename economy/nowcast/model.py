"""Nowcast of Danish quarterly GDP growth with a two-factor dynamic factor model
(Grenestam & Schmith 2021, after Bok et al. 2017), and a test on past quarters."""
import warnings,sys;warnings.filterwarnings('ignore');sys.dont_write_bytecode=True
import numpy as np,pandas as pd
from statsmodels.tsa.statespace.dynamic_factor_mq import DynamicFactorMQ
from raw2 import M,Q
mi=lambda n:pd.period_range('2003-01',periods=n,freq='M');qi=lambda n:pd.period_range('2003Q1',periods=n,freq='Q')
lev=pd.DataFrame({k:pd.Series(v,index=mi(len(v)),dtype=float) for k,v in M.items()})
gq=pd.DataFrame({k:pd.Series(v,index=qi(len(v)),dtype=float) for k,v in Q.items()})
# days after the end of the period before a figure is out (memo's lags; Eurostat's calendar where the memo has none)
LAG={'ip':38,'pharma':38,'ip_de':38,'retail':25,'esi':-1,'ici':-1,'cons':-1,'serv':-1,'gdp_ea':30,'gdp_de':30,'gdp':45}
def transform(kind):
    d={}
    for k in lev:
        s=lev[k]
        if k in('ip','pharma','ip_de','retail'): d[k]=100*np.log(s).diff()
        else: d[k]=s.diff() if kind=='diff' else s
    return pd.DataFrame(d)
def cut(mon,qua,day):
    """Only what had been published on that day."""
    a,b=mon.copy(),qua.copy()
    for c in a: a.loc[(a.index.to_timestamp(how='end').normalize()+pd.Timedelta(days=LAG[c]))>day,c]=np.nan
    for c in b: b.loc[(b.index.to_timestamp(how='end').normalize()+pd.Timedelta(days=LAG[c]))>day,c]=np.nan
    return a,b
def tame(x):
    """Blank one-off glitches (a strike, a reporting error) using past data only."""
    med=x.median();mad=(x-med).abs().median()*1.4826
    return x.where((x-med).abs()<=8*mad)
def nowcast(cols,day,target,kind='diff',factors=2,params=None,iar=False,quarterly=('gdp','gdp_ea','gdp_de')):
    a,b=cut(transform(kind)[list(cols)],gq[list(quarterly)],day)
    end=max(target.asfreq('M',how='end'),pd.Period(day,'M'))
    idx=pd.period_range('2003-02',end,freq='M');a=a.reindex(idx);b=b.reindex(pd.period_range('2003Q1',end.asfreq('Q'),freq='Q'))
    if 'pharma' in a: a['pharma']=tame(a['pharma'])     # only here: a filter on every series also deletes real collapses
    mk=lambda x,y:DynamicFactorMQ(x,endog_quarterly=y,factors=factors,factor_orders=1,idiosyncratic_ar1=iar)
    if params is None:
        x,y=a.copy(),b.copy()                    # estimate without the 2020 swings, then use all data
        x.loc[(x.index>='2020-03')&(x.index<='2020-12')]=np.nan;y.loc[(y.index>='2020Q1')&(y.index<='2020Q4')]=np.nan
        r=mk(x,y).fit(disp=False,maxiter=500,tolerance=1e-6)
        r.steps=len(r.mle_retvals.get('llf',[])) if hasattr(r,'mle_retvals') else -1
        params=r
    r=params.apply(a,endog_quarterly=b,retain_standardization=True)
    f=r.get_prediction(start=target.asfreq('M',how='end'),end=target.asfreq('M',how='end'))
    return float(f.predicted_mean['gdp'].iloc[0]),float(f.se_mean['gdp'].iloc[0]) if hasattr(f.se_mean,'columns') else np.nan,params
FULL=('ip','retail','pharma','ip_de','ici','cons','serv')
if __name__=='__main__':
    import time;t=time.time();q=pd.Period('2019Q3','Q')
    print(nowcast(FULL,pd.Timestamp('2019-09-30'),q)[:2],'actual',gq['gdp'][q],round(time.time()-t,1),'s')
