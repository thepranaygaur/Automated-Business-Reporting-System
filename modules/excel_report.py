from io import BytesIO
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, Reference

def generate_excel(r):
    wb=Workbook(); wb.remove(wb.active)
    def sheet(name,headers,rows):
        ws=wb.create_sheet(name); ws.append(headers)
        for row in rows:
            clean=[]
            for v in row:
                if pd.isna(v): v=None
                elif hasattr(v,'item'): v=v.item()
                if isinstance(v,str) and v.startswith(('=','+','-','@')): v="'"+v
                clean.append(v)
            ws.append(clean)
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for c in ws[1]: c.fill=PatternFill('solid',fgColor='173B50'); c.font=Font(color='FFFFFF',bold=True)
        for i,h in enumerate(headers,1):
            ws.column_dimensions[get_column_letter(i)].width=min(65,max(16,len(str(h))+3,max((len(str(c.value or '')) for c in list(ws.columns)[i-1][:100]),default=0)+2))
            for row in ws.iter_rows(min_row=2,min_col=i,max_col=i):
                c=row[0]
                if h in ('Revenue','Cost','Profit'): c.number_format='"₹"#,##0.00'
                elif h in ('Margin (%)','Revenue share (%)'): c.number_format='0.00"%"'
                elif h=='OrderDate': c.number_format='yyyy-mm-dd'
        return ws
    ws=sheet('KPI Summary',['Metric','Current','Previous'],[[k,v,r['previous'].get(k)] for k,v in r['metrics'].items()])
    for row in ws.iter_rows(min_row=2):
        for c in row[1:]: c.number_format=('#,##0' if row[0].value in ('Orders','Units') else '0.00"%"' if row[0].value=='Profit margin (%)' else '"₹"#,##0.00')
    ws=sheet('Period Changes',['Metric','Change','Unit'],[[k,v,'pp' if k=='Margin change (pp)' else '%'] for k,v in r['growth'].items()]);
    for c in ws['B'][1:]: c.number_format='0.00'
    def frame(name,t): return sheet(name,list(t.columns),t.itertuples(index=False,name=None))
    ws=frame('Monthly Trends',r['trends']); chart=LineChart(); chart.title='Monthly revenue and profit'; chart.add_data(Reference(ws,min_col=2,max_col=3,min_row=1,max_row=ws.max_row),titles_from_data=True); chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=ws.max_row)); ws.add_chart(chart,'F2')
    for dim,t in r['segments'].items(): frame(dim+' Performance',t)
    frame('Anomaly Screening',r['flags']); frame('Filtered Data',r['current']); sheet('Data Quality',['Measure','Count'],r['quality'].items())
    ws=sheet('Executive Insights',['Section','Insight'],[(k,x) for k,lines in r['sections'].items() for x in lines]); ws.column_dimensions['B'].width=100
    for row in ws.iter_rows(min_row=2): row[1].alignment=Alignment(wrap_text=True,vertical='top'); ws.row_dimensions[row[0].row].height=45
    sheet('Report Details',['Setting','Value'],[('Period',' to '.join(r['period'])),('Previous period',' to '.join(r['previous_period'])),('Mode',r['mode']),('Currency','INR'),('Anomaly screening ready',r['anomaly_ready']),('Quality scope','Source before filters')]+[(k,', '.join(v) or 'All') for k,v in r['filters'].items()]); out=BytesIO(); wb.save(out); return out.getvalue()
