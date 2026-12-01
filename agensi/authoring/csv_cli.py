
def main():
    obj = input_object(['source', 'seed', 'sessions', 'events', 'csv', 'emit_csv'])
    rows, source, seed = dataset(obj)
    if type(obj.get('emit_csv', False)) is not bool:
        raise ValueError('emit_csv must be boolean')
    text = write_csv(rows)
    audit = validate(rows)
    result = {'schema_version':'1.0', 'source':source, 'synthetic':source=='synthetic',
              'seed':seed, 'dataset_sha256':hashlib.sha256(text.encode()).hexdigest(), 'audit':audit, 'rows':rows,
              'summary':{'min_mid_ticks':min((r['bid']+r['ask'])/2 for r in rows),
                         'max_mid_ticks':max((r['bid']+r['ask'])/2 for r in rows),
                         'mean_spread_ticks':sum(r['ask']-r['bid'] for r in rows)/len(rows),
                         'observed_trade_events':sum(r['trade_side']!='none' for r in rows)},
              'limitations':['CSV values are user assertions, not authenticated market observations.',
                             'Input prices are integer ticks, not raw currency prices. Single symbol only.']}
    if obj.get('emit_csv', False):
        result['csv'] = text
    return result

if __name__ == '__main__':
    launch(main)
