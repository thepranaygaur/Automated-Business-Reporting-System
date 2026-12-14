from modules.analytics import DIMENSIONS, breakdown, monthly_trends, anomalies
from modules.ai_insights import render_sections

def build_report(current, metrics, previous, growth, period, previous_period, previous_rows, quality, sections, mode, filters):
    flags, ready = anomalies(current,*period)
    return dict(current=current.copy(), metrics=metrics, previous=previous if previous_rows else {}, growth=growth, period=tuple(map(str,period)), previous_period=tuple(str(x.date()) for x in previous_period), quality=quality, sections={k:v or ['No items identified by the available rules.'] for k,v in sections.items()}, mode=mode, filters=filters, trends=monthly_trends(current), segments={d:breakdown(current,d) for d in DIMENSIONS if d in current}, flags=flags, anomaly_ready=ready)

def format_metric(k,v):
    import pandas as pd
    if v is None or pd.isna(v): return 'N/A'
    if k in ('Orders','Units'): return f'{v:,.0f}'
    if k=='Profit margin (%)': return f'{v:,.2f}%'
    return f'INR {v:,.2f}'
