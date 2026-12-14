from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from matplotlib.figure import Figure
from modules.report_data import format_metric

def generate_pdf(r):
    out=BytesIO(); styles=getSampleStyleSheet(); story=[]
    def text(s,style='BodyText'):
        return Paragraph(escape(str(s).replace('₹','INR ').replace('−','-')),styles[style])
    def add(s,style='BodyText'): story.append(text(s,style))
    def table(rows,widths):
        t=Table([[text(x) for x in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dce9ef')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f1f5f9')]),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),7)])); story.append(t)
    def chart(frame,x,ys,title):
        if frame.empty:return
        fig=Figure(figsize=(7,2.5),layout='constrained'); ax=fig.subplots()
        for y in ys: ax.plot(frame[x].astype(str),frame[y],marker='o',label=y)
        ax.set_title(title); ax.set_ylabel('INR'); ax.tick_params(axis='x',rotation=35); ax.legend(); ax.grid(axis='y',alpha=.2)
        buf=BytesIO(); fig.savefig(buf,format='png',dpi=140); buf.seek(0); story.append(Image(buf,width=475,height=170))
    add('Business Performance Report','Title'); add('Reporting period: '+' to '.join(r['period'])); add('Previous comparison: '+' to '.join(r['previous_period'])); add('Insight mode: '+r['mode']); add('Filters: '+('; '.join(k+': '+', '.join(v) for k,v in r['filters'].items() if v) or 'All')); add('Currency: INR | Snapshot of selected records')
    add('KPI scorecard','Heading2'); table([['Metric','Current','Previous']]+[[k,format_metric(k,v),format_metric(k,r['previous'].get(k))] for k,v in r['metrics'].items()],[155,160,160])
    add('Period changes','Heading2'); table([['Metric','Change']]+[[k,'N/A' if v is None else f'{v:+.2f}'+(' pp' if k=='Margin change (pp)' else '%')] for k,v in r['growth'].items()],[235,240])
    for h,lines in r['sections'].items():
        add(h,'Heading2')
        for line in lines:add('• '+line)
    add('Monthly performance','Heading2'); chart(r['trends'],'Month',['Revenue','Profit'],'Monthly revenue and profit')
    for dim,t in r['segments'].items():
        add(dim+' performance (top 10 by revenue)','Heading2'); table([[dim,'Revenue','Profit']]+[[str(row[dim]),format_metric('Revenue',row.Revenue),format_metric('Profit',row.Profit)] for _,row in t.head(10).iterrows()],[155,160,160])
    add('Data quality (source before filters)','Heading2'); table([['Measure','Count']]+[[k.replace('_',' '),v] for k,v in r['quality'].items()],[330,145]); add('Anomaly screening: '+(str(int(r['flags'].Flag.sum()))+' months flagged' if r['anomaly_ready'] else 'Insufficient eligible months or variation.'))
    def footer(c,d): c.setFont('Helvetica',9); c.drawString(42,25,'Business reporting | INR'); c.drawRightString(553,25,f'Page {d.page}')
    SimpleDocTemplate(out,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=36,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer); return out.getvalue()
