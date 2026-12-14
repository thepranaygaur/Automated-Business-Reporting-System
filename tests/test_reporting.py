import unittest, json
from pathlib import Path
from datetime import date
import pandas as pd
from modules.data_processor import prepare_data
from modules.kpi_engine import compare
from modules.analytics import anomalies
from modules.ai_insights import build_facts, fallback, validate, generate
from run_reports import resolve_period
ROOT=Path(__file__).resolve().parents[1]
class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=json.loads((ROOT/'config/reporting.json').read_text())
        cls.raw=pd.read_csv(ROOT/'data/sample/business_sales.csv')
        cls.df,cls.quality=prepare_data(cls.raw,cls.cfg['mapping'])
    def test_annual(self):
        a,b,g,p,n,m=compare(self.df,'2025-01-01','2025-12-31'); self.assertEqual(n,2400); self.assertAlmostEqual(a['Revenue'],8014882.5); self.assertEqual(m,0)
    def test_december(self):
        a,b,g,p,n,m=compare(self.df,'2025-12-01','2025-12-31'); self.assertEqual(n,197); self.assertAlmostEqual(a['Revenue'],701900); self.assertAlmostEqual(g['Orders'],-3.43,places=2)
    def test_periods(self):
        for f,d,s,e in [('daily','2025-12-15','2025-12-14','2025-12-14'),('weekly','2025-12-15','2025-12-08','2025-12-14'),('monthly','2026-01-01','2025-12-01','2025-12-31')]:
            self.assertEqual(tuple(map(str,resolve_period(dict(self.cfg,frequency=f),date.fromisoformat(d)))),(s,e))
    def test_invalid_row(self):
        raw=self.raw.head(2).copy(); raw.loc[raw.index[0],'Quantity']=-1; d,q=prepare_data(raw,self.cfg['mapping']); self.assertEqual(q['excluded_rows'],1)
    def test_anomalies(self):
        t,ready=anomalies(self.df,'2025-01-01','2025-12-31'); self.assertTrue(ready); self.assertEqual(int(t.Flag.sum()),0)
        self.assertFalse(anomalies(self.df,'2025-12-01','2025-12-31')[1])
    def test_ai_validation(self):
        a,b,g,p,n,m=compare(self.df,'2025-12-01','2025-12-31'); facts=build_facts(self.df[self.df.OrderDate.between('2025-12-01','2025-12-31')],a,g,('2025-12-01','2025-12-31'),self.quality,m); plan=fallback(facts); validate(plan,facts); self.assertTrue(plan['risk_ids']); plan['summary_ids'].append('F999'); self.assertRaises(ValueError,validate,plan,facts)
        class Broken:
            def chat(self,**kw): raise RuntimeError('offline')
        self.assertEqual(generate(facts,Broken())[1],'Deterministic fallback')
if __name__=='__main__': unittest.main()
