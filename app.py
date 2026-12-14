from pathlib import Path
import json
import hashlib
from modules.report_data import build_report
from modules.pdf_report import generate_pdf
from modules.excel_report import generate_excel
from modules.ai_insights import build_facts, generate, fallback, render_sections
import pandas as pd
import streamlit as st
import plotly.express as px
from modules.analytics import DIMENSIONS, breakdown, monthly_trends, anomalies
from modules.data_processor import prepare_data, REQUIRED
from modules.kpi_engine import compare
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='Business Reporting System',layout='wide')
st.title('Automated Business Reporting System')
from modules.scheduler_ui import scheduling_page
if st.sidebar.radio('Workspace', ['Business Dashboard','Automation & Scheduling']) == 'Automation & Scheduling':
    scheduling_page(ROOT)
    st.stop()
u=st.file_uploader('Upload CSV or XLSX',type=['csv','xlsx'])
try:
    if u is None: raw=pd.read_csv(ROOT/'data/sample/business_sales.csv')
    elif u.name.lower().endswith('.xlsx'):
        book=pd.ExcelFile(u); raw=pd.read_excel(book,sheet_name=st.selectbox('Sheet',book.sheet_names))
    else: raw=pd.read_csv(u)
    st.write('Source preview'); st.dataframe(raw.head(10))
    options=[None]+list(raw.columns)
    with st.expander('Column mapping',expanded=not all(c in raw for c in REQUIRED)):
        mapping={c:st.selectbox(c,options,index=options.index(c) if c in options else 0,key='map_'+c) for c in REQUIRED}
    if None in mapping.values(): st.info('Map all required columns.'); st.stop()
    df,quality=prepare_data(raw,mapping)
    st.subheader('Data quality')
    labels={'input_rows':'Input rows','valid_rows':'Valid rows','excluded_rows':'Excluded rows','exact_duplicate_rows_flagged':'Duplicates flagged'}
    for col,(key,label) in zip(st.columns(4),labels.items()):
        col.metric(label,f'{quality[key]:,}')
    if quality['excluded_rows'] or quality['exact_duplicate_rows_flagged']:
        st.warning('Review excluded rows and flagged duplicates before reporting.')
    else:
        st.success('All rows valid. No exact duplicates detected.')
    if df.empty: st.warning('No valid rows.'); st.stop()
    lo,hi=df.OrderDate.min().date(),df.OrderDate.max().date()
    filters={}
    with st.sidebar:
        st.header('Business filters')
        for dim in DIMENSIONS:
            if dim in df:
                df[dim]=df[dim].fillna('Unknown').astype(str)
                choices=sorted(df[dim].unique())
                selected=st.multiselect(dim,choices,help='Empty selection means all values.')
                filters[dim]=selected
                if selected: df=df[df[dim].isin(selected)]
    period=st.date_input('Reporting period',(lo,hi),min_value=lo,max_value=hi)
    if len(period)!=2: st.stop()
    a,b,g,p,n,m=compare(df,*period)
    st.caption(f'Current rows: {n} | Previous rows: {m} | Previous period: {p[0].date()} to {p[1].date()} (equal number of days)')
    if not n: st.warning('No records in selected period.'); st.stop()
    if not m: st.info('No previous-period records; growth unavailable.')
    def fmt(k,v):
        if v is None or pd.isna(v): return 'N/A'
        if k in ('Orders','Units'): return f'{v:,.0f}'
        if k=='Profit margin (%)': return f'{v:,.2f}%'
        return f'₹{v:,.2f}'
    for i,(k,v) in enumerate(a.items()):
        if i%4==0: cols=st.columns(4)
        delta=g.get('Margin change (pp)' if k=='Profit margin (%)' else k)
        suffix=' pp' if k=='Profit margin (%)' else '%'
        cols[i%4].metric(k,fmt(k,v),None if delta is None else f'{delta:+.2f}{suffix}')
    st.write('Period comparison'); st.dataframe(pd.DataFrame({'Current':{k:fmt(k,v) for k,v in a.items()},'Previous':{k:fmt(k,v if m else None) for k,v in b.items()}}))
    st.subheader('Growth and margin change')
    for col,(k,v) in zip(st.columns(4),g.items()):
        suffix=' pp' if k=='Margin change (pp)' else '%'
        col.metric(k if k=='Margin change (pp)' else k+' growth','N/A' if v is None else f'{v:+.2f}{suffix}')
    current=df[df.OrderDate.between(pd.Timestamp(period[0]),pd.Timestamp(period[1]))]
    st.header('Business analytics')
    trend=monthly_trends(current)
    st.plotly_chart(px.line(trend,x='Month',y=['Revenue','Profit'],markers=True,title='Monthly revenue and profit',labels={'value':'Amount (₹)','variable':'Metric'}),use_container_width=True)
    def display_table(t):
        formats={c:'₹{:,.2f}' for c in ['Revenue','Cost','Profit'] if c in t}
        formats.update({c:'{:.2f}%' for c in ['Margin (%)','Revenue share (%)'] if c in t})
        st.dataframe(t.style.format(formats,na_rep='N/A'),use_container_width=True,hide_index=True)
    available=[d for d in DIMENSIONS if d in current]
    if available:
        tabs=st.tabs(available)
        for dim,tab in zip(available,tabs):
            with tab:
                t=breakdown(current,dim)
                if dim=='Product':
                    metric=st.selectbox('Rank products by',['Revenue','Profit','Margin (%)'])
                    direction=st.radio('Ranking',['Top','Bottom'],horizontal=True)
                    count=st.slider('Number of products',1,max(2,min(20,len(t))),min(5,len(t)))
                    t=t.dropna(subset=[metric]).sort_values(metric,ascending=direction=='Bottom').head(count)
                else: metric='Revenue'
                fig=px.bar(t,x=dim,y=metric,color='Profit',title=f'{dim} performance',labels={metric:metric if metric.endswith('(%)') else metric+' (₹)'})
                st.plotly_chart(fig,use_container_width=True)
                display_table(t)
        st.caption('Order counts by segment may overlap when an order contains multiple products.')
    else: st.info('No optional business dimensions available.')
    st.subheader('Revenue anomaly screening')
    flags,ready=anomalies(current,*period)
    if ready:
        st.caption('Descriptive screening: absolute monthly revenue z-score ≥ 2. Flags are not proof of errors or causes.')
        st.plotly_chart(px.scatter(flags,x='Month',y='Revenue',color='Flag',labels={'Revenue':'Revenue (₹)'}),use_container_width=True)
        display_table(flags[flags.Flag])
        if not flags.Flag.any(): st.info('No months exceeded the screening threshold.')
    else: st.info('Screening requires at least six observed complete calendar months with varying revenue.')
    st.header('Executive business insights')
    facts=build_facts(current,a,g,period,quality,m)
    key=hashlib.sha256(json.dumps(facts,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    cache=st.session_state.setdefault('insight_cache',{})
    if st.button('Generate AI executive summary'):
        with st.spinner('Selecting verified business insights...'):
            cache[key]=generate(facts)
            if len(cache)>20: cache.pop(next(iter(cache)))
    if st.button('Use instant offline summary'):
        cache[key]=(fallback(facts),'Deterministic fallback',None)
    if key in cache:
        plan,mode,error=cache[key]
        st.caption('Report mode: '+mode+' | Verified facts and approved recommendations only')
        if error: st.warning('AI unavailable or response rejected ('+error+'). Showing offline summary.')
        sections={h:lines or ["No items identified by the available rules."] for h,lines in render_sections(plan,facts).items()}
        for heading,lines in sections.items():
            st.subheader(heading)
            if not lines: st.info('No items identified by the available rules.')
            for line in lines: st.text(line)
        report='\n\n'.join(h+'\n'+'\n'.join('- '+x for x in lines) for h,lines in sections.items())
        st.download_button('Download executive summary',report.encode('utf-8'),'executive_summary.txt','text/plain')
    else: st.info('Generate a summary for the current period and filters.')
    st.header('Professional report exports')
    export_plan,export_mode,_=cache.get(key,(fallback(facts),'Deterministic fallback',None))
    st.caption('Export insight mode: '+export_mode+' | Current dates and filters')
    payload=build_report(current,a,b,g,period,p,m,quality,render_sections(export_plan,facts),export_mode,filters)
    # Prepare on demand; avoid generating files on every dashboard rerun.
    export_key=hashlib.sha256((key+str(filters)+str(export_plan)+export_mode+current.to_csv(index=False)+str(b)).encode()).hexdigest()
    if st.button('Prepare PDF and Excel reports'):
        with st.spinner('Preparing reports...'):
            st.session_state['report_exports']=(export_key,generate_pdf(payload),generate_excel(payload))
    saved=st.session_state.get('report_exports')
    if saved and saved[0]==export_key:
        stem=f'business_report_{period[0]}_{period[1]}'
        c1,c2=st.columns(2)
        c1.download_button('Download PDF report',saved[1],stem+'.pdf','application/pdf')
        c2.download_button('Download Excel report',saved[2],stem+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    st.download_button('Download filtered data',current.to_csv(index=False).encode('utf-8-sig'),'filtered_business_data.csv','text/csv')
    with st.expander('Cleaned data preview'): st.dataframe(current.head(20))
except Exception as exc: st.error(str(exc))
