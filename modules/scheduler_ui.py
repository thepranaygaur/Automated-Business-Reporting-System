import json, subprocess, sys, os, tempfile
from datetime import date, time
import pandas as pd
import streamlit as st
from modules.data_processor import REQUIRED, prepare_data
from modules.analytics import DIMENSIONS

TASK = 'Automated Business Reporting'

def save_config(path, cfg):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        tmp=f.name
        json.dump(cfg,f,indent=2,ensure_ascii=False)
    try: os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def scheduling_page(root):
    st.header('Automation & Scheduling')
    path=root/'config/reporting.json'
    try: cfg=json.loads(path.read_text(encoding='utf-8'))
    except Exception as e: st.error(f'Cannot load configuration: {e}'); return
    sched=cfg.get('schedule',{})
    source=st.text_input('Persistent CSV or XLSX path',cfg['source'])
    st.caption('Use a file on disk, not a temporary dashboard upload. Refresh this file before each scheduled run.')
    try:
        file=root/source
        sheet=0
        if file.suffix.lower()=='.xlsx':
            book=pd.ExcelFile(file); names=book.sheet_names; old=cfg.get('sheet',0); idx=old if isinstance(old,int) and 0<=old<len(names) else names.index(old) if old in names else 0
            sheet=st.selectbox('Worksheet',names,index=idx); raw=pd.read_excel(book,sheet_name=sheet)
        elif file.suffix.lower()=='.csv': raw=pd.read_csv(file)
        else: raise ValueError('Select a CSV or XLSX file')
        opts=list(raw.columns)
        mapping={k:st.selectbox(k,opts,index=opts.index(cfg.get('mapping',{}).get(k,k)) if cfg.get('mapping',{}).get(k,k) in opts else 0,key='schedule_map_'+k) for k in REQUIRED}
        df,quality=prepare_data(raw,mapping)
        if df.empty: raise ValueError('No valid records')
    except Exception as e: st.warning(str(e)); return
    filters={}
    with st.expander('Business filters'):
        for dim in DIMENSIONS:
            if dim in df:
                vals=sorted(df[dim].fillna('Unknown').astype(str).unique()); filters[dim]=st.multiselect(dim,vals,default=[v for v in cfg.get('filters',{}).get(dim,[]) if v in vals],key='schedule_filter_'+dim)
    frequencies=['custom','daily','weekly','monthly']; freq=st.selectbox('Reporting frequency',frequencies,index=frequencies.index(cfg['frequency']))
    start=st.date_input('Custom start',date.fromisoformat(cfg.get('start','2025-12-01'))) if freq=='custom' else date.fromisoformat(cfg.get('start','2025-12-01'))
    end=st.date_input('Custom end',date.fromisoformat(cfg.get('end','2025-12-31'))) if freq=='custom' else date.fromisoformat(cfg.get('end','2025-12-31'))
    trigger=st.selectbox('Execution frequency',['daily','weekly','monthly'],index=['daily','weekly','monthly'].index(sched.get('trigger',freq if freq!='custom' else 'daily'))) if freq=='custom' else freq
    t=st.time_input('Execution time (local)',time.fromisoformat(sched.get('time','09:00')))
    days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
    day=st.selectbox('Day of week',days,index=days.index(sched.get('weekday','Monday'))) if trigger=='weekly' else 'Monday'
    md=st.number_input('Day of month',1,28,int(sched.get('monthday',1))) if trigger=='monthly' else 1
    ai=st.checkbox('Enable AI insights',cfg.get('use_ai',False)); pdf=st.checkbox('PDF report',cfg.get('export_pdf',True)); excel=st.checkbox('Excel report',cfg.get('export_excel',True))
    new=dict(source=source,sheet=sheet,frequency=freq,start=str(start),end=str(end),mapping=mapping,filters=filters,use_ai=ai,export_pdf=pdf,export_excel=excel,schedule=dict(trigger=trigger,time=t.strftime('%H:%M'),weekday=day,monthday=int(md)))
    if st.button('Save configuration'):
        if start>end or not(pdf or excel): st.error('Check dates and select at least one report format.')
        else: save_config(path,new); st.success('Configuration saved. Register or update the Windows task using the command below.')
    st.caption('Custom dates repeat the same historical report; use daily/weekly/monthly for fresh production data.')
    st.code('powershell -NoProfile -ExecutionPolicy Bypass -File ".\\setup_schedule.ps1"',language='powershell')
    st.caption('Run from project folder after saving. Repeat after changing schedule time or frequency.')
    if st.button('Run saved configuration now'):
        with st.spinner('Generating reports...'):
            p=subprocess.run([sys.executable,str(root/'run_reports.py')],cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace')
        if p.returncode==0: st.success('Reports generated')
        else: st.error('Report generation failed')
        st.code((p.stdout+p.stderr)[-6000:])
    st.subheader('Windows task status')
    if os.name=='nt':
        p=subprocess.run(['schtasks','/Query','/TN',TASK,'/V','/FO','LIST'],capture_output=True,text=True,errors='replace')
        if p.returncode==0: st.code(p.stdout)
        else: st.info('Task not found or inaccessible.')
        cols=st.columns(3)
        for col,label,args in zip(cols,['Enable','Disable','Delete'],[['/Change','/ENABLE'],['/Change','/DISABLE'],['/Delete','/F']]):
            if col.button(label+' task',disabled=(label=='Delete' and not st.session_state.get('confirm_delete',False))):
                p=subprocess.run(['schtasks',*args,'/TN',TASK],capture_output=True,text=True,errors='replace')
                if p.returncode: st.error(p.stderr or p.stdout)
                else: st.success(label+' successful'); st.rerun()
        st.checkbox('Confirm task deletion',key='confirm_delete')
    else: st.info('Windows task management is available on Windows only.')
    st.subheader('Execution history')
    log=root/'logs/reporting.log'
    if log.exists(): st.code('\n'.join(log.read_text(encoding='utf-8',errors='replace').splitlines()[-30:]))
    st.subheader('Saved reports')
    files=sorted([*root.glob('reports/pdf/*.pdf'),*root.glob('reports/excel/*.xlsx')],key=lambda p:p.stat().st_mtime,reverse=True)
    for f in files[:20]: st.download_button(f.name,f.read_bytes(),f.name,key=str(f))
