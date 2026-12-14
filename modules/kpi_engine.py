import pandas as pd

def divide(a,b): return float(a/b) if b else None

def metrics(df):
    r,c,q = (float(df[x].sum()) for x in ['Revenue','Cost','Quantity'])
    n = int(df.OrderID.nunique())
    return {'Revenue':r,'Cost':c,'Profit':r-c,'Orders':n,'Units':q,'Average order value':divide(r,n),'Profit margin (%)':divide(100*(r-c),r),'Average selling price':divide(r,q)}

def compare(df,start,end):
    start,end = pd.Timestamp(start),pd.Timestamp(end)
    if end<start: raise ValueError('End date must follow start date.')
    days=(end-start).days+1
    prev_end=start-pd.Timedelta(days=1); prev_start=start-pd.Timedelta(days=days)
    current=df[df.OrderDate.between(start,end)]; previous=df[df.OrderDate.between(prev_start,prev_end)]
    a,b=metrics(current),metrics(previous)
    growth={k:divide(100*(a[k]-b[k]),abs(b[k])) if len(previous) and len(current) else None for k in ['Revenue','Profit','Orders']}
    growth['Margin change (pp)']=a['Profit margin (%)']-b['Profit margin (%)'] if a['Profit margin (%)'] is not None and b['Profit margin (%)'] is not None else None
    return a,b,growth,(prev_start,prev_end),len(current),len(previous)
