
def main():
    obj = input_object(['seed', 'count', 'commands'])
    if 'commands' in obj:
        if 'seed' in obj or 'count' in obj:
            raise ValueError('commands and generator settings are mutually exclusive')
        flow = obj['commands']
        if not isinstance(flow, list) or not 1 <= len(flow) <= 500:
            raise ValueError('commands must contain 1 to 500 items')
    else:
        flow = commands(bounded(obj.get('count',100),1,500,'count'), bounded(obj.get('seed',42),0,1000000,'seed'))
    engine = Engine()
    responses = []
    for command in flow:
        if not isinstance(command, dict) or set(command)-{'type','request_id','order_id','participant','side','price','quantity','tif'}:
            raise ValueError('unknown exchange command key')
        for key in ['participant','request_id','order_id']:
            value=command.get(key)
            if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}',value):
                raise ValueError('unsafe or missing command identifier')
        responses.append(engine.execute(command))
    state=engine.state()
    inventory=sum(p['inventory'] for p in state['balances'].values())
    cash=sum(p['cash'] for p in state['balances'].values())
    if inventory != 0 or cash != 0:
        raise ValueError('conservation invariant failed')
    recovered=Engine.restore(json.loads(json.dumps(engine.dump())))
    if recovered.state()!=state:
        raise ValueError('snapshot round-trip failed')
    return {'schema_version':'1.0','source':'simulated exchange commands','commands':flow,
            'command_sha256':hashlib.sha256(json.dumps(flow,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'responses':responses,'state':state,'conservation':{'cash_ticks':cash,'inventory_units':inventory},
            'snapshot_round_trip_equal':True,
            'limitations':['In-memory systems simulation, not a live exchange.',
                           'No capital or margin checks, fees, self-trade prevention, broker access or trade recommendations.',
                           'Snapshot round-trip checks serialization only; no durable journal or crash-recovery guarantee.']}

if __name__ == '__main__':
    launch(main)
