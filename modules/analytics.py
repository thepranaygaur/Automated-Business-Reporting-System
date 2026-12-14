import pandas as pd
import numpy as np

DIMENSIONS = ['Region','Category','Product','Channel']

def breakdown(df, dimension):
    if dimension not in DIMENSIONS or dimension not in df:
        raise ValueError('Dimension unavailable')
    d=df.copy()
    d[dimension]=d[dimension].fillna('Unknown').astype(str)
    out=d.groupby(dimension,dropna=False).agg(Revenue=('Revenue','sum'),Cost=('Cost','sum'),Profit=('Profit','sum'),Orders=('OrderID','nunique'),Units=('Quantity','sum')).reset_index()
    out['Margin (%)']=100*out.Profit/out.Revenue.replace(0,np.nan)
    total=out.Revenue.sum()
    out['Revenue share (%)']=100*out.Revenue/total if total else np.nan
    return out.sort_values('Revenue',ascending=False).reset_index(drop=True)

def monthly_trends(df):
    d=df.assign(Month=df.OrderDate.dt.to_period('M').astype(str))
    return d.groupby('Month').agg(Revenue=('Revenue','sum'),Profit=('Profit','sum'),Orders=('OrderID','nunique')).reset_index()

def anomalies(df,start,end):
    # Compare only fully covered calendar months; require at least six observed months.
    t=monthly_trends(df)
    months=pd.PeriodIndex(t.Month,freq='M')
    t=t.loc[(months.start_time>=pd.Timestamp(start)) & (months.end_time.normalize()<=pd.Timestamp(end))].copy()
    if len(t)<6 or t.Revenue.std(ddof=0)==0:
        return t.assign(ZScore=np.nan,Flag=False),False
    t['ZScore']=(t.Revenue-t.Revenue.mean())/t.Revenue.std(ddof=0)
    t['Flag']=t.ZScore.abs()>=2
    return t,True
