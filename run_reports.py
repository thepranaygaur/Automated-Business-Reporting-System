"""Headless reporting entry point. Run from any working directory."""
import argparse, json, logging, sys
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4
import pandas as pd
from modules.data_processor import prepare_data
from modules.kpi_engine import compare
from modules.analytics import DIMENSIONS
from modules.ai_insights import build_facts, fallback, generate, render_sections
from modules.report_data import build_report
from modules.pdf_report import generate_pdf
from modules.excel_report import generate_excel
ROOT = Path(__file__).resolve().parent

def resolve_period(cfg, today):
    frequency = cfg['frequency']
    if frequency == 'custom':
        start, end = date.fromisoformat(cfg['start']), date.fromisoformat(cfg['end'])
    elif frequency == 'daily':
        start = end = today - timedelta(days=1)
    elif frequency == 'weekly':
        monday = today - timedelta(days=today.weekday())
        start, end = monday-timedelta(days=7), monday-timedelta(days=1)
    elif frequency == 'monthly':
        end = today.replace(day=1)-timedelta(days=1)
        start = end.replace(day=1)
    else: raise ValueError('Unknown frequency')
    if start > end: raise ValueError('Start date exceeds end date')
    return start,end

def run(cfg, today):
    period = resolve_period(cfg,today)
    source = ROOT / cfg['source']
    if source.suffix.lower() == '.xlsx': raw = pd.read_excel(source,sheet_name=cfg.get('sheet',0))
    elif source.suffix.lower() == '.csv': raw = pd.read_csv(source)
    else: raise ValueError('Source must be CSV or XLSX')
    df, quality = prepare_data(raw,cfg['mapping'])
    filters = cfg.get('filters',{})
    for dim in DIMENSIONS:
        if dim in df: df[dim] = df[dim].fillna('Unknown').astype(str)
    for dim, values in filters.items():
        if dim not in DIMENSIONS or dim not in df or not isinstance(values,list): raise ValueError(f'Invalid filter: {dim}')
        if values: df = df[df[dim].isin(values)]
    a,b,g,p,n,m = compare(df,*period)
    if not n: raise ValueError(f'No records for {period}; check source freshness and filters')
    current = df[df.OrderDate.between(*map(pd.Timestamp,period))]
    facts = build_facts(current,a,g,period,quality,m)
    plan,mode,error = generate(facts) if cfg.get('use_ai',False) else (fallback(facts),'Deterministic fallback',None)
    if error: logging.warning('AI fallback: %s',error)
    payload = build_report(current,a,b,g,period,p,m,quality,render_sections(plan,facts),mode,filters)
    pdf = generate_pdf(payload) if cfg.get("export_pdf",True) else None
    excel = generate_excel(payload) if cfg.get("export_excel",True) else None
    if pdf is None and excel is None: raise ValueError("Select at least one export format")
    stem = f'business_{cfg["frequency"]}_{period[0]}_{period[1]}_{uuid4().hex[:12]}'
    paths = [ROOT/'reports/pdf'/f'{stem}.pdf',ROOT/'reports/excel'/f'{stem}.xlsx']
    outputs = [(p,c) for p,c in zip(paths,[pdf,excel]) if c is not None]
    paths = [p for p,c in outputs]
    try:
        for path,content in outputs:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)
    except Exception:
        for path in paths: path.unlink(missing_ok=True)
        raise
    logging.info('SUCCESS period=%s rows=%s revenue=%.2f mode=%s files=%s',period,n,a['Revenue'],mode,paths)
    return paths

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default='config/reporting.json')
    parser.add_argument('--as-of',help='Override local date for historical testing (YYYY-MM-DD)')
    parser.add_argument('--frequency',choices=['daily','weekly','monthly','custom'])
    args=parser.parse_args()
    (ROOT/'logs').mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s',handlers=[logging.FileHandler(ROOT/'logs/reporting.log',encoding='utf-8'),logging.StreamHandler()])
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    try:
        cfg=json.loads((ROOT/args.config).read_text(encoding='utf-8'))
        if args.frequency: cfg['frequency']=args.frequency
        run(cfg,date.fromisoformat(args.as_of) if args.as_of else date.today())
        return 0
    except Exception:
        logging.exception('FAILED report generation')
        return 1
if __name__=='__main__': sys.exit(main())
