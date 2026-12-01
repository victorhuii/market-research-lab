"""Validate and build the review-only Agensi ZIP using a fixed file allowlist."""
from pathlib import Path
import ast,hashlib,json,re,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE/'marketlab-research'
FILES=['SKILL.md','LICENSE.txt','requirements.txt',
       'scripts/analyze_csv.py','scripts/run_research.py','scripts/render_report.py','scripts/simulate_exchange.py',
       'references/schemas.md','references/methodology.md','references/provenance.json',
       'examples/synthetic-request.json','examples/synthetic-fixture.csv','examples/synthetic-research.json',
       'examples/synthetic-report.md','examples/synthetic-sensitivity.json','examples/csv-report.md',
       'examples/exchange-request.json','examples/exchange-output.json','examples/verified.md']
FORBIDDEN_MODULES={'os','socket','requests','urllib','http','subprocess','pickle','marshal','ctypes','importlib'}
SECRET_PATTERNS=[r'AKIA[0-9A-Z]{16}',r'gh[pousr]_[A-Za-z0-9]{30,}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',r'sk-[A-Za-z0-9]{40,}']

def validate():
    manifest={}
    for name in FILES:
        path=ROOT/name
        assert path.is_file() and not path.is_symlink(),name
        raw=path.read_bytes();text=raw.decode('utf-8')
        assert '\x00' not in text,name
        for pattern in SECRET_PATTERNS:assert not re.search(pattern,text),f'Possible secret in {name}'
        if name.endswith('.py'):
            assert len(raw)<20_000,f'{name} exceeds 20 KB logic guideline'
            for node in ast.walk(ast.parse(text)):
                if isinstance(node,ast.Import):
                    assert all(n.name.split('.')[0] not in FORBIDDEN_MODULES for n in node.names),name
                if isinstance(node,ast.ImportFrom):assert (node.module or '').split('.')[0] not in FORBIDDEN_MODULES|{'marketlab'},name
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','open','__import__'},name
        manifest[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    skill=(ROOT/'SKILL.md').read_text()
    assert skill.startswith('---\n') and re.search(r'^name: marketlab-research$',skill,re.M)
    assert re.search(r'^description: .+',skill,re.M)
    for target in re.findall(r'\]\(([^)]+)\)',skill):
        assert '://' not in target and (ROOT/target).is_file(),target
    provenance=json.loads((ROOT/'references/provenance.json').read_text())
    for name,digest in provenance['source_files'].items():assert hashlib.sha256((HERE.parent/name).read_bytes()).hexdigest()==digest,'Source drift: '+name
    assert len(manifest)<100 and sum(v['bytes'] for v in manifest.values())<5*1024*1024
    return manifest

def build():
    manifest=validate()
    (ROOT/'MANIFEST.json').write_text(json.dumps({'version':'1.0.0','files':manifest},sort_keys=True,indent=2)+'\n')
    dist=HERE/'dist';dist.mkdir(exist_ok=True)
    path=dist/'marketlab-research-1.0.0.zip'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for name in sorted(FILES+['MANIFEST.json']):
            item=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED;item.external_attr=0o100644<<16
            archive.writestr(item,(ROOT/name).read_bytes(),compresslevel=9)
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist())==len(FILES)+1
        assert sum(n.endswith('SKILL.md') for n in archive.namelist())==1
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    (dist/(path.name+'.sha256')).write_text(digest+'  '+path.name+'\n')
    scan={'archive':path.name,'bytes':path.stat().st_size,'files':len(FILES)+1,'sha256':digest,
          'local_checks':{'root_skill':True,'utf8_text_only':True,'fixed_allowlist':True,'no_runtime_network_or_dynamic_code':True,'high_confidence_secret_patterns_clear':True,'source_hashes_current':True,'zip_crc_valid':True},
          'scope':'Local checks only. Not an Agensi scan, security certification or approval; intentional file output may be flagged by the marketplace.'}
    (HERE/'package-checks.json').write_text(json.dumps(scan,indent=2)+'\n')
    print(json.dumps(scan,indent=2))
    return path

if __name__=='__main__':build()
