import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from marketlab.data import synthetic,write_csv,validate
from marketlab.engine import Engine
from marketlab.flow import commands
from marketlab.research import Settings,run
PACKAGE=ROOT/'agensi/marketlab-research'


def invoke(name,value=None,raw=None):
    # A single randomly named script, no package files, unrelated cwd, isolated path.
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'standalone.py'
        path.write_bytes((PACKAGE/'scripts'/name).read_bytes())
        p=subprocess.run([sys.executable,'-I',str(path)],cwd=directory,
                         input=raw if raw is not None else json.dumps(value),
                         text=True,capture_output=True,timeout=90)
    return p


def result(name,value):
    p=invoke(name,value)
    if p.returncode:raise AssertionError(p.stderr)
    return json.loads(p.stdout)


class SkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.request={'source':'synthetic','seed':12,'sessions':5,'events':60}
        cls.data=result('analyze_csv.py',cls.request)
        cls.research=result('run_research.py',cls.data)
        cls.report=result('render_report.py',cls.research)

    def fails(self,name,value=None,raw=None):
        p=invoke(name,value,raw)
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertEqual(p.stdout,'')
        error=json.loads(p.stderr)
        self.assertIn('Invalid input',error['message'])
        return p

    def test_isolated_data_matches_original(self):
        rows=synthetic(12,5,60)
        self.assertEqual(self.data['rows'],rows)
        self.assertEqual(self.data['audit'],validate(rows))
        self.assertEqual(self.data['dataset_sha256'],hashlib.sha256(write_csv(rows).encode()).hexdigest())

    def test_research_matches_original(self):
        original=run(Settings(seed=12),synthetic(12,5,60))
        for key in ['predictions','splits','sample_counts','frames','model_selection','selected_C','audit','dataset_sha256']:
            self.assertEqual(self.research[key],original[key],key)
        for actual,expected in zip(self.research['strategies'],original['strategies']):
            expected.pop('curve')
            self.assertEqual(actual,expected)

    def test_research_determinism_and_source_integrity(self):
        self.assertEqual(result('run_research.py',self.data),self.research)
        provenance=json.loads((PACKAGE/'references/provenance.json').read_text())
        for path,digest in provenance['source_files'].items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)

    def test_csv_workflow_is_not_relabelled_synthetic(self):
        data=result('analyze_csv.py',{'source':'csv','csv':write_csv(self.data['rows'])})
        self.assertFalse(data['synthetic'])
        self.assertEqual(data['dataset_sha256'],self.data['dataset_sha256'])
        research=result('run_research.py',data)
        self.assertEqual(research['source'],'csv')
        self.assertFalse(research['synthetic'])
        report=result('render_report.py',research)
        self.assertIn('USER-PROVIDED CSV',report['markdown'])
        self.assertNotIn('SYNTHETIC DEMONSTRATION',report['markdown'])

    def test_report_reproduces_base_and_sensitivity_without_fit(self):
        self.assertFalse(self.report['sensitivity']['model_retrained'])
        self.assertEqual(len(self.report['baseline']),9)
        self.assertEqual(len(self.report['sensitivity']['rows']),81)
        for actual,prior in zip(self.report['baseline'],self.research['strategies']):
            for key in ['pnl','fees','drawdown','fills','max_inventory']:
                self.assertAlmostEqual(actual[key],prior[key],places=5)
        for row in self.report['baseline']:
            found=[r for r in self.report['sensitivity']['rows'] if r['fee_bps']==1 and r['latency_events']==1 and r['strategy']==row['strategy'] and r['fill']==row['fill']][0]
            self.assertAlmostEqual(found['pnl'],row['pnl'],places=6)
        for strategy in ['fixed','inventory','signal']:
            for fill in ['touch','through','queue']:
                group=[r for r in self.report['sensitivity']['rows'] if r['latency_events']==1 and r['strategy']==strategy and r['fill']==fill]
                self.assertEqual(len({r['fills'] for r in group}),1)
                self.assertTrue(all(a['pnl']+1e-5>=b['pnl'] for a,b in zip(group,group[1:])))

    def test_report_repeat_and_custom_grid(self):
        self.assertEqual(result('render_report.py',self.research),self.report)
        research=copy.deepcopy(self.research)
        research['sensitivity']={'fees_bps':[2],'latencies':[3]}
        self.assertEqual(len(result('render_report.py',research)['sensitivity']['rows']),9)

    def test_exchange_matches_original_and_exact_conservation(self):
        exchange=result('simulate_exchange.py',{'seed':12,'count':40})
        engine=Engine();flow=commands(40,12)
        self.assertEqual(exchange['commands'],flow)
        self.assertEqual(exchange['responses'],[engine.execute(c) for c in flow])
        self.assertEqual(exchange['state'],engine.state())
        self.assertEqual(exchange['conservation'],{'cash_ticks':0,'inventory_units':0})
        self.assertTrue(exchange['snapshot_round_trip_equal'])

    def test_exchange_fifo_maker_price_and_request_deduplication(self):
        a=dict(type='order',request_id='r1',order_id='a',participant='a',side='sell',price=100,quantity=2)
        b=dict(a,request_id='r2',order_id='b',participant='b')
        take=dict(type='order',request_id='r3',order_id='c',participant='c',side='buy',price=101,quantity=3,tif='IOC')
        r=result('simulate_exchange.py',{'commands':[a,b,take,take]})
        self.assertEqual([t['maker'] for t in r['state']['trades']],['a','b'])
        self.assertEqual([t['price'] for t in r['state']['trades']],[100,100])
        self.assertEqual(r['state']['sequence'],3)
        self.assertEqual(r['state']['asks'],[{'price':100,'quantity':1}])
        self.assertEqual(r['responses'][-1],r['responses'][-2])
        changed=dict(take,quantity=1)
        self.fails('simulate_exchange.py',{'commands':[a,b,take,changed]})

    def test_no_package_imports_network_or_dynamic_code(self):
        import ast
        forbidden={'socket','requests','urllib','http','subprocess','pickle','marshal','ctypes','importlib','os'}
        for path in (PACKAGE/'scripts').glob('*.py'):
            self.assertLessEqual(path.stat().st_size,20*1024,path.name)
            tree=ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    self.assertFalse(any(n.name.split('.')[0] in forbidden for n in node.names),path.name)
                if isinstance(node,ast.ImportFrom):self.assertNotIn((node.module or '').split('.')[0],forbidden|{'marketlab'})
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):self.assertNotIn(node.func.id,{'eval','exec','compile','open','__import__'})

    def test_malformed_json_finite_values_and_unknown_keys(self):
        for raw in ['{"source":"synthetic","source":"csv"}','{"seed":NaN}','{"seed":1e999}','[]','{']:
            self.fails('analyze_csv.py',raw=raw)
        self.fails('analyze_csv.py',dict(self.request,api_key='not-a-credential'))
        self.fails('analyze_csv.py',dict(self.request,seed=True))

    def test_resource_limits(self):
        self.fails('analyze_csv.py',dict(self.request,sessions=20,events=500))
        self.fails('simulate_exchange.py',{'count':501})
        self.fails('analyze_csv.py',raw=' '*((8*1024*1024)+1))
        research=copy.deepcopy(self.research);research['sensitivity']={'fees_bps':[0,1,2,3,4]}
        self.fails('render_report.py',research)

    def test_csv_rejects_corrupt_book_time_columns_and_unsafe_cells(self):
        for key,value in [('bid',self.data['rows'][0]['ask']),('timestamp',self.data['rows'][0]['timestamp']),('session','=2+2'),('symbol','<script>'),('trade_side','unexpected')]:
            rows=copy.deepcopy(self.data['rows']);rows[1][key]=value
            self.fails('analyze_csv.py',{'source':'csv','csv':write_csv(rows)})
        self.fails('analyze_csv.py',{'source':'csv','csv':'wrong,header\n1,2'})

    def test_data_fingerprint_and_setting_validation(self):
        data=copy.deepcopy(self.data);data['rows'][0]['bid']-=1
        self.fails('run_research.py',data)
        for setting in [{'latency':0},{'fee_bps':-1},{'position_limit':True},{'unknown':3}]:
            data=dict(self.data,settings=setting)
            self.fails('run_research.py',data)

    def test_report_rejects_modified_totals_and_invalid_signals(self):
        research=copy.deepcopy(self.research);research['strategies'][0]['pnl']+=1
        self.fails('render_report.py',research)
        research=copy.deepcopy(self.research);research['frames'][0]['signal']=2
        self.fails('render_report.py',research)

    def test_no_secret_cells_reflected_in_errors(self):
        secret='private-customer-note'
        p=self.fails('analyze_csv.py',{'source':'csv','csv':secret})
        self.assertNotIn(secret,p.stderr)


if __name__=='__main__':unittest.main()
