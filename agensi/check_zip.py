"""Check exact ZIP integrity, deterministic rebuild and single-script execution."""
from pathlib import Path
import json,hashlib,tempfile,subprocess,sys,zipfile,runpy
HERE=Path(__file__).resolve().parent
path=HERE/'dist/marketlab-research-1.0.0.zip'
before=hashlib.sha256(path.read_bytes()).hexdigest()
runpy.run_path(str(HERE/'package.py'))['build']()
assert hashlib.sha256(path.read_bytes()).hexdigest()==before,'Nondeterministic ZIP'
with zipfile.ZipFile(path) as archive:
 manifest=json.loads(archive.read('MANIFEST.json'))
 assert set(archive.namelist())==set(manifest['files'])|{'MANIFEST.json'}
 for name,meta in manifest['files'].items():
  assert name==str(Path(name)) and not Path(name).is_absolute() and '..' not in Path(name).parts
  assert hashlib.sha256(archive.read(name)).hexdigest()==meta['sha256']
 def execute(name,payload):
  with tempfile.TemporaryDirectory() as directory:
   script=Path(directory)/'only-file.py';script.write_bytes(archive.read('scripts/'+name))
   output=subprocess.run([sys.executable,'-I',str(script)],input=json.dumps(payload),text=True,capture_output=True,cwd=directory,check=True,timeout=90)
   return json.loads(output.stdout)
 data=execute('analyze_csv.py',json.loads(archive.read('examples/synthetic-request.json')))
 research=execute('run_research.py',data)
 assert research==json.loads(archive.read('examples/synthetic-research.json'))
 report=execute('render_report.py',research)
 assert report['markdown']==archive.read('examples/synthetic-report.md').decode()
 exchange=execute('simulate_exchange.py',json.loads(archive.read('examples/exchange-request.json')))
 assert exchange==json.loads(archive.read('examples/exchange-output.json'))
print('ZIP hashes, unchanged rebuild and all four isolated packaged scripts verified.')
