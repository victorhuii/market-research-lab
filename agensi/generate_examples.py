"""Execute shipped scripts as isolated single-file Agensi-style runs; record real results."""
from pathlib import Path
import tempfile,subprocess,json,sys,hashlib
HERE=Path(__file__).resolve().parent
PACKAGE=HERE/'marketlab-research'
OUT=PACKAGE/'examples'

def run(name,payload):
 with tempfile.TemporaryDirectory() as folder:
  path=Path(folder)/'step.py';path.write_bytes((PACKAGE/'scripts'/name).read_bytes())
  command=[sys.executable,'-I',str(path)]
  result=subprocess.run(command,input=json.dumps(payload),cwd=folder,text=True,capture_output=True,check=True)
  return json.loads(result.stdout)

request={'source':'synthetic','seed':12,'sessions':5,'events':60,'emit_csv':True}
data=run('analyze_csv.py',request)
(OUT/'synthetic-request.json').write_text(json.dumps(request,indent=2)+'\n')
(OUT/'synthetic-fixture.csv').write_text(data.pop('csv'),newline='')
research=run('run_research.py',data)
report=run('render_report.py',research)
(OUT/'synthetic-research.json').write_text(json.dumps(research,indent=2)+'\n')
(OUT/'synthetic-report.md').write_text(report['markdown'])
(OUT/'synthetic-sensitivity.json').write_text(json.dumps({k:v for k,v in report.items() if k!='markdown'},indent=2)+'\n')
csv_result=run('analyze_csv.py',{'source':'csv','csv':(OUT/'synthetic-fixture.csv').read_text()})
assert csv_result['dataset_sha256']==research['dataset_sha256']
csv_research=run('run_research.py',csv_result)
csv_report=run('render_report.py',csv_research)
(OUT/'csv-report.md').write_text(csv_report['markdown'])
commands=[dict(type='order',request_id='r1',order_id='s1',participant='maker',side='sell',price=100,quantity=3),dict(type='order',request_id='r2',order_id='b1',participant='taker',side='buy',price=101,quantity=2,tif='IOC')]
exchange=run('simulate_exchange.py',{'commands':commands})
(OUT/'exchange-request.json').write_text(json.dumps({'commands':commands},indent=2)+'\n')
(OUT/'exchange-output.json').write_text(json.dumps(exchange,indent=2)+'\n')
text='''# Verified examples

These outputs were computed by the shipped Python scripts, copied individually into temporary directories and executed with isolated Python paths. No application package files were available. Scientific libraries were installed in the host Python environment. This models Agensi's documented script delivery; it is not a live marketplace acceptance test.

## Synthetic research and sensitivity

**Prompt:** Use MarketLab Research to generate five synthetic sessions of 60 snapshots with seed 12. Compare the prediction baselines and all three market-making strategies under each fill assumption. Analyze fees 0, 1 and 3 bps and latency 1, 2 and 5 events. Return the exact Markdown report and JSON results. Do not use a live data service.

**Executed inputs:** `synthetic-request.json` → analyze_csv.py; its dataset output → run_research.py; that research output → render_report.py.

'''
text+=f"**Verified output:** {research['audit']['rows']} normalized snapshots; sample counts {research['sample_counts']}; selected C {research['selected_C']}; nine base strategy/fill outcomes; {len(report['sensitivity']['rows'])} frozen-signal sensitivity outcomes. Dataset SHA-256: `{research['dataset_sha256']}`. Logistic macro F1 {research['predictions']['logistic']['macro_f1']:.6f}.\n\n"
text+='The complete computed report is `synthetic-report.md`, research output is `synthetic-research.json`, and all scenario outputs are in `synthetic-sensitivity.json`. Synthetic P&L is not evidence of live profitability.\n\n'
text+='''## User-provided CSV workflow

**Prompt:** Analyze the attached synthetic-fixture.csv as user-provided CSV. Audit it, then produce the same research and fee/latency sensitivity report. Make clear that this test fixture was generated synthetically and is not an independent market dataset.

**Execution:** Supply the actual CSV text as the `csv` field with `source` set to `csv`; pass the resulting normalized dataset to research, then the research result to the renderer. Fixture files are demonstration inputs; scripts never read package-relative files.

'''
text+=f"**Verified output:** {csv_result['audit']['rows']} rows, source `csv`, `synthetic:false` (input mode, not an authenticity claim), normalized hash `{csv_result['dataset_sha256']}`. Full output: `csv-report.md`. This fixture came from the synthetic generator, and its provenance remains synthetic even when exercising CSV mode.\n\n"
text+='''## Deterministic exchange

**Prompt:** Simulate a maker selling three units at 100 ticks, then an IOC taker buying two units with a 101-tick limit. Show execution price, remaining book and conservation checks.

**Executed request:** `exchange-request.json` → simulate_exchange.py.

'''
text+=f"**Verified output:** trade price {exchange['state']['trades'][0]['price']} ticks, quantity {exchange['state']['trades'][0]['quantity']}; remaining ask {exchange['state']['asks']}; cash/inventory totals {exchange['conservation']}; snapshot round-trip {exchange['snapshot_round_trip_equal']}. Full result: `exchange-output.json`.\n"
(OUT/'verified.md').write_text(text)
manifest={'python':sys.version.split()[0],'example_checks':'Executed, not hand-written numeric results','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.iterdir()) if p.is_file()}}
(HERE/'verified-examples.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Verified examples generated:',len(manifest['files']))
