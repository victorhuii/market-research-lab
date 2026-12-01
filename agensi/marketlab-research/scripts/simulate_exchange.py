# Copyright 2026 Victor Hui. MIT.
import json, random, hashlib, re
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict, dataclass

def positive_int(value, name):
    if type(value) is not int or not 0 < value <= 1_000_000_000:
        raise ValueError(f'{name} must be an integer from 1 to 1000000000')
    return value

def identifier(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 100:
        raise ValueError(f'{name} must be a nonempty string of at most 100 characters')
    return value

@dataclass
class Order:
    order_id: str
    participant: str
    side: str
    price: int
    quantity: int
    sequence: int

class Engine:
    def __init__(self):
        self.sequence = 0
        self.orders = {}
        self.used_ids = set()
        self.requests = {}
        self.trades = []
        self.balances = defaultdict(lambda: {'cash': 0, 'inventory': 0})

    def execute(self, command):
        if not isinstance(command, dict):
            raise ValueError('command must be an object')
        c = deepcopy(command)
        request_id = identifier(c.get('request_id'), 'request_id')
        if request_id in self.requests:
            previous, response = self.requests[request_id]
            if previous != c:
                raise ValueError('request_id was already used for a different command')
            return deepcopy(response)
        participant = identifier(c.get('participant'), 'participant')
        kind = c.get('type')
        order_id = identifier(c.get('order_id'), 'order_id')
        if kind == 'cancel':
            if order_id not in self.orders:
                raise ValueError('order is not resting; it may have filled or been cancelled')
            if self.orders[order_id].participant != participant:
                raise ValueError('only the order owner can cancel it')
        elif kind == 'order':
            if order_id in self.used_ids:
                raise ValueError('order_id has already been used')
            if c.get('side') not in ('buy', 'sell'):
                raise ValueError('side must be buy or sell')
            if c.get('tif', 'GTC') not in ('GTC', 'IOC'):
                raise ValueError('tif must be GTC or IOC')
            positive_int(c.get('price'), 'price')
            positive_int(c.get('quantity'), 'quantity')
        else:
            raise ValueError('type must be order or cancel')
        self.sequence += 1
        trades = []
        if kind == 'cancel':
            cancelled = self.orders.pop(order_id).quantity
            remaining = cancelled
        else:
            self.used_ids.add(order_id)
            incoming = Order(order_id, participant, c['side'], c['price'], c['quantity'], self.sequence)
            opposite = sorted((o for o in self.orders.values() if o.side != incoming.side),
                              key=lambda o: (o.price if incoming.side == 'buy' else -o.price, o.sequence))
            for maker in opposite:
                if incoming.quantity == 0:
                    break
                if (incoming.side == 'buy' and maker.price > incoming.price) or (incoming.side == 'sell' and maker.price < incoming.price):
                    break
                size = min(incoming.quantity, maker.quantity)
                buyer = participant if incoming.side == 'buy' else maker.participant
                seller = maker.participant if incoming.side == 'buy' else participant
                trade = dict(trade_id=len(self.trades) + 1, sequence=self.sequence, price=maker.price,
                             quantity=size, buyer=buyer, seller=seller, maker=maker.order_id, taker=order_id)
                self.trades.append(trade)
                trades.append(trade)
                for owner, sign in ((buyer, 1), (seller, -1)):
                    self.balances[owner]['inventory'] += sign * size
                    self.balances[owner]['cash'] -= sign * size * maker.price
                incoming.quantity -= size
                maker.quantity -= size
                if maker.quantity == 0:
                    del self.orders[maker.order_id]
            remaining = incoming.quantity
            cancelled = remaining if c.get('tif') == 'IOC' else 0
            if remaining and not cancelled:
                self.orders[order_id] = incoming
        response = dict(sequence=self.sequence, order_id=order_id, trades=trades,
                        resting=remaining - cancelled, cancelled=cancelled)
        self.requests[request_id] = (c, deepcopy(response))
        return response

    def state(self):
        levels = {'buy': defaultdict(int), 'sell': defaultdict(int)}
        for o in self.orders.values():
            levels[o.side][o.price] += o.quantity
        return dict(sequence=self.sequence,
                    bids=[dict(price=p, quantity=q) for p, q in sorted(levels['buy'].items(), reverse=True)],
                    asks=[dict(price=p, quantity=q) for p, q in sorted(levels['sell'].items())],
                    orders=[asdict(o) for o in sorted(self.orders.values(), key=lambda o: o.sequence)],
                    trades=deepcopy(self.trades), balances=deepcopy(dict(self.balances)))

    def dump(self):
        return dict(sequence=self.sequence, orders=[asdict(o) for o in self.orders.values()],
                    used_ids=sorted(self.used_ids), requests=self.requests,
                    trades=self.trades, balances=dict(self.balances))

    @classmethod
    def restore(cls, data):
        e = cls()
        e.sequence = data['sequence']
        e.orders = {o['order_id']: Order(**o) for o in data['orders']}
        e.used_ids = set(data['used_ids'])
        e.requests = data['requests']
        e.trades = data['trades']
        e.balances.update(data['balances'])
        return e

def commands(count=100, seed=42, initial=None):
    rng = random.Random(seed)
    reference = deepcopy(initial) if initial else Engine()
    result = []
    participants = ['maker-a', 'maker-b', 'taker-a', 'taker-b']
    for _ in range(count):
        key = f'flow-{reference.sequence + 1}'
        resting = [o for o in reference.orders.values() if o.participant in participants]
        if resting and rng.random() < .15:
            order = rng.choice(resting)
            command = dict(type='cancel', request_id=key, order_id=order.order_id, participant=order.participant)
        else:
            command = dict(type='order', request_id=key, order_id=key,
                           participant=rng.choice(participants), side=rng.choice(['buy', 'sell']),
                           price=rng.randint(9995, 10005), quantity=rng.randint(1, 8),
                           tif='IOC' if rng.random() < .35 else 'GTC')
        reference.execute(command)
        result.append(command)
    return result

import sys, csv, math

MAX_INPUT = 8 * 1024 * 1024

def input_object(allowed):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def constant(value):
        raise ValueError('non-finite JSON value')
    def real(text):
        value=float(text)
        if not math.isfinite(value): raise ValueError('non-finite JSON number')
        return value
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError('JSON input exceeds 8 MiB')
    obj = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant, parse_float=real)
    if not isinstance(obj, dict) or set(obj) - set(allowed):
        raise ValueError('unknown JSON fields')
    return obj

def bounded(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'invalid integer: {name}')
    return value

def emit(value):
    print(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False))

def launch(function):
    try:
        emit(function())
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, UnicodeError, csv.Error) as error:
        print(json.dumps({'error': type(error).__name__, 'message': 'Invalid input. Check the documented schema and limits.'}), file=sys.stderr)
        raise SystemExit(2) from None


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
