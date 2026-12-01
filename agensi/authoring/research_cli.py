
def main():
    obj = input_object(['source','synthetic','seed','dataset_sha256','audit','summary','rows','csv','limitations','settings','schema_version'])
    rows, source = obj.get('rows'), obj.get('source')
    if source not in ('synthetic','csv') or not isinstance(rows,list) or not 100 <= len(rows) <= 5000 or any(not isinstance(r,dict) or set(r)!=set(FIELDS) for r in rows):
        raise ValueError('invalid prepared dataset')
    for row in rows:
        for key in ['session','symbol']:
            if not isinstance(row.get(key),str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]*',row[key]):
                raise ValueError('unsafe identifier')
    validate(rows)
    digest=hashlib.sha256(write_csv(rows).encode()).hexdigest()
    if 'dataset_sha256' in obj and obj['dataset_sha256']!=digest:
        raise ValueError('dataset hash mismatch')
    options = obj.get('settings', {})
    if not isinstance(options,dict) or set(options)-{'horizon','fee_bps','latency','position_limit','half_spread','tick_value'}:
        raise ValueError('bad setting')
    result = run(Settings(seed=bounded(obj.get('seed',42),0,1000000,'seed'),**options),rows,source=source)
    result['schema_version']='1.0'
    result['provenance']='seeded synthetic demonstration' if source=='synthetic' else 'user-provided CSV; authenticity and licensing not verified'
    for item in result['strategies']:
        item.pop('curve',None)
    return result

if __name__ == '__main__':
    launch(main)
