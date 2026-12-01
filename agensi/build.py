"""Flatten first-party source into independent, inspectable Agensi runtime scripts."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'agensi'
OUT=HERE/'marketlab-research'

def select(path,names):
    text=(ROOT/path).read_text()
    tree=ast.parse(text)
    selected=[]
    for node in tree.body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in names:
            selected.append('\n'.join(text.splitlines()[node.decorator_list[0].lineno-1:node.end_lineno]) if getattr(node,'decorator_list',None) else ast.get_source_segment(text,node))
        elif isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in node.targets):
            selected.append('\n'.join(text.splitlines()[node.decorator_list[0].lineno-1:node.end_lineno]) if getattr(node,'decorator_list',None) else ast.get_source_segment(text,node))
    return '\n\n'.join(selected)+'\n'

def fragment(name):return (HERE/'authoring'/name).read_text()
def write(name,imports,parts):
    header='# Copyright 2026 Victor Hui. MIT.\n'
    text=header+imports+'\n'+ '\n'.join(parts)
    ast.parse(text)
    (OUT/'scripts'/name).write_text(text)
    print(name,len(text.encode()),'bytes')

data=select('marketlab/data.py',{'FIELDS','INTEGER_FIELDS','synthetic','validate','read_csv','write_csv'})
common=fragment('io.py')
imports='import csv, io, math, random, json, hashlib\nfrom collections import Counter, defaultdict\n'
research=select('marketlab/research.py',{'LABELS','FEATURES','Settings','feature_rows','chronological_split','probabilities','metrics','replay','run'})
research=research.replace("rows = synthetic(settings.seed) if rows is None else rows", "if rows is None: raise ValueError('prepared rows required')")
research_data=select('marketlab/data.py',{'FIELDS','INTEGER_FIELDS','validate','write_csv'})
write('run_research.py',imports.replace('random, ', '')+'import re\n'+'from dataclasses import asdict, dataclass\nimport numpy as np\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.metrics import classification_report, confusion_matrix, f1_score, log_loss\nfrom sklearn.pipeline import make_pipeline\nfrom sklearn.preprocessing import StandardScaler\n',[research_data,research,common,fragment('research_cli.py')])
write('analyze_csv.py',imports,[data,common,fragment('inputs.py'),fragment('csv_cli.py')])
engine=select('marketlab/engine.py',{'positive_int','identifier','Order','Engine'})
flow=select('marketlab/flow.py',{'commands'})
write('simulate_exchange.py','import json, random, hashlib, re\nfrom collections import defaultdict\nfrom copy import deepcopy\nfrom dataclasses import asdict, dataclass\n',[engine,flow,common,fragment('exchange_cli.py')])
# Report runtime uses an unchanged replay implementation; numpy mean is its only NumPy use.
replay=select('marketlab/research.py',{'Settings','replay'}).replace("float(np.mean([e['markout'] for e in executions]))", "sum(e['markout'] for e in executions) / len(executions)")
report=HERE/'authoring/report_cli.py'
if report.exists():
 write('render_report.py','import json, math, hashlib, re\nfrom collections import defaultdict\nfrom dataclasses import dataclass, asdict, replace\n',[replay,common,report.read_text()])
provenance={'source_commit': __import__('subprocess').check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_files':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'marketlab').glob('*.py')) if p.name in ['data.py','research.py','engine.py','flow.py']},'method':'Named functions/classes/constants copied verbatim; explicit wrappers add bounds. Research requires explicit prepared rows; report replay replaces only NumPy mean with arithmetic mean. Original app files unchanged.'}
(OUT/'references/provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
