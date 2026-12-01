# Copyright 2026 Victor Hui. MIT.
import json, math, hashlib, re
from collections import defaultdict
from dataclasses import dataclass, asdict, replace

@dataclass(frozen=True)
class Settings:
    seed: int = 42
    horizon: int = 5
    fee_bps: float = 1.0
    latency: int = 1
    position_limit: int = 10
    half_spread: int = 1
    tick_value: float = .01

    def check(self):
        for name, low, high in [('seed', 0, 1000000), ('horizon', 1, 20), ('latency', 1, 10), ('position_limit', 1, 100), ('half_spread', 1, 20)]:
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{name} must be an integer from {low} to {high}')
        for name, low, high in [('fee_bps', 0, 100), ('tick_value', .000001, 1000)]:
            value = getattr(self, name)
            if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f'{name} must be finite and between {low} and {high}')

def replay(rows, signals, settings, strategy, fill):
    """Quotes decided at t-latency; cancel/replace effective at t, one unit per side.

    Trade-at-touch is optimistic. Strict-through requires a price beyond the quote.
    Queue proxy additionally consumes displayed decision-time depth. No exact queue claim.
    """
    inventory, cash, peak, drawdown, exposure, turnover, fees = 0, 0., 0., 0., 0, 0., 0.
    fills, opportunities = 0, 0
    curve, executions = [], []
    for i, r in enumerate(rows):
        if i >= settings.latency:
            decision_index = i - settings.latency
            d = rows[decision_index]
            mid = (d['bid'] + d['ask']) / 2
            shift = 0
            if strategy != 'fixed':
                # Inventory observed at decision time, not at activation time.
                old_inventory = curve[decision_index]['inventory'] if decision_index < len(curve) else inventory
                shift -= round(old_inventory / settings.position_limit * settings.half_spread)
            if strategy == 'signal':
                shift += round(signals[decision_index] * 2)
            bid = min(d['ask'] - 1, math.floor(mid) - settings.half_spread + shift)
            ask = max(d['bid'] + 1, math.ceil(mid) + settings.half_spread + shift)
            for side, price in [('buy', bid), ('sell', ask)]:
                sign = 1 if side == 'buy' else -1
                if not -settings.position_limit <= inventory + sign <= settings.position_limit:
                    continue
                opportunities += 1
                opposite_trade = r['trade_side'] == ('sell' if side == 'buy' else 'buy')
                touches = r['trade_price'] <= price if side == 'buy' else r['trade_price'] >= price
                through = r['trade_price'] < price if side == 'buy' else r['trade_price'] > price
                # Conservative queue proxy assumes all displayed same-side depth is ahead.
                queue_depth = d['bid_size'] if side == 'buy' else d['ask_size']
                enough = fill != 'queue' or r['trade_quantity'] > queue_depth
                if opposite_trade and r['trade_quantity'] > 0 and (through if fill == 'through' else touches) and enough:
                    fee = price * settings.tick_value * settings.fee_bps / 10000
                    cash -= sign * price * settings.tick_value + fee
                    inventory += sign
                    turnover += price * settings.tick_value
                    fees += fee
                    fills += 1
                    future = rows[min(len(rows)-1, i + settings.horizon)]
                    markout = sign * ((future['bid'] + future['ask']) / 2 - price) * settings.tick_value
                    executions.append(dict(index=i, side=side, price=price, markout=markout))
        equity = cash + inventory * (r['bid'] + r['ask']) / 2 * settings.tick_value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
        exposure = max(exposure, abs(inventory))
        curve.append(dict(equity=round(equity, 6), inventory=inventory, cash=round(cash, 6)))
    return dict(pnl=curve[-1]['equity'], drawdown=round(drawdown, 6), max_inventory=exposure,
                fills=fills, opportunities=opportunities, fill_rate=fills / max(1, opportunities),
                turnover=round(turnover, 6), fees=round(fees, 6),
                mean_markout=sum(e['markout'] for e in executions) / len(executions) if executions else None,
                curve=curve, executions=executions)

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


def safe(value):
    text=str(value)
    for old,new in [('&','&amp;'),('<','&lt;'),('>','&gt;'),('|','&#124;'),('`','&#96;'),('\n',' ')]:
        text=text.replace(old,new)
    return text

def finite(value,low=-1e30,high=1e30):
    if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('invalid finite number')
    return value

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def aggregate(frames,settings,strategy,fill):
    groups=defaultdict(list)
    for r in frames:
        groups[r['session']].append(r)
    total=fees=turnover=peak=drawdown=0.0
    fills=opportunities=maximum=0
    for rows in groups.values():
        result=replay(rows,[r['signal'] for r in rows],settings,strategy,fill)
        for point in result['curve']:
            equity=point['equity']+total
            peak=max(peak,equity)
            drawdown=max(drawdown,peak-equity)
        total+=result['pnl'];fees+=result['fees'];turnover+=result['turnover']
        fills+=result['fills'];opportunities+=result['opportunities'];maximum=max(maximum,result['max_inventory'])
    return dict(strategy=strategy,fill=fill,pnl=round(total,6),drawdown=round(drawdown,6),
                fees=round(fees,6),turnover=round(turnover,6),fills=fills,
                max_inventory=maximum,fill_rate=fills/max(1,opportunities))

def check_frames(frames):
    if not isinstance(frames,list) or not 1 <= len(frames) <= 5000:
        raise ValueError('invalid held-out frames')
    previous=-1;closed=set();session=None
    for r in frames:
        if not isinstance(r,dict) or not isinstance(r.get('session'),str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}',r['session']):
            raise ValueError('invalid frame session')
        for key in ['timestamp','bid','ask','bid_size','ask_size','trade_price','trade_quantity']:
            bounded(r.get(key),0,10**15,key)
        if r['timestamp']<=previous or not 0<r['bid']<r['ask'] or min(r['bid_size'],r['ask_size'])<=0:
            raise ValueError('invalid frame book or order')
        if r['trade_side'] not in ['buy','sell','none'] or (r['trade_side']=='none' and (r['trade_price'] or r['trade_quantity'])) or (r['trade_side']!='none' and min(r['trade_price'],r['trade_quantity'])<=0):
            raise ValueError('invalid frame trade')
        finite(r.get('signal'),-1,1)
        if r['session']!=session:
            if r['session'] in closed:raise ValueError('noncontiguous sessions')
            if session is not None:closed.add(session)
            session=r['session']
        previous=r['timestamp']

def main():
    obj=input_object(['source','synthetic','settings','audit','dataset_sha256','splits','sample_counts','features','labels',
                      'model_selection','selected_C','predictions','per_session_predictions','strategies','frames',
                      'limitations','schema_version','provenance','sensitivity'])
    if obj.get('schema_version')!='1.0' or obj.get('source') not in ['synthetic','csv'] or not re.fullmatch('[0-9a-f]{64}',obj.get('dataset_sha256','')):
        raise ValueError('need research result schema 1.0')
    settings=Settings(**obj['settings']);settings.check()
    frames=obj['frames'];check_frames(frames)
    splits=obj['splits']
    if set(splits)!={'train','validation','test'} or any(not isinstance(splits[k],list) or not splits[k] for k in splits):raise ValueError('invalid splits')
    flat=[s for k in ['train','validation','test'] for s in splits[k]]
    if any(not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}',s) for s in flat) or len(set(flat))!=len(flat) or set(r['session'] for r in frames)!=set(splits['test']):raise ValueError('invalid session separation')
    sensitivity=obj.get('sensitivity',{})
    if not isinstance(sensitivity,dict) or set(sensitivity)-{'fees_bps','latencies'}:raise ValueError('invalid sensitivity configuration')
    fees=sensitivity.get('fees_bps',[0,1,3]);latencies=sensitivity.get('latencies',[1,2,5])
    if not isinstance(fees,list) or not isinstance(latencies,list) or not 1<=len(fees)<=4 or not 1<=len(latencies)<=4:raise ValueError('sensitivity grid is limited to 4 by 4')
    for fee in fees:finite(fee,0,100)
    for latency in latencies:bounded(latency,1,10,'latency')
    if len(set(fees))!=len(fees) or len(set(latencies))!=len(latencies):raise ValueError('duplicate sensitivity values')
    baseline=[aggregate(frames,settings,strategy,fill) for strategy in ['fixed','inventory','signal'] for fill in ['touch','through','queue']]
    # Reproduce the reported base execution totals before doing counterfactual replays.
    original=obj['strategies']
    if not isinstance(original,list) or len(original)!=9:raise ValueError('need nine original strategy rows')
    indexed={(r['strategy'],r['fill']):r for r in original}
    for row in baseline:
        prior=indexed[(row['strategy'],row['fill'])]
        for key in ['pnl','drawdown','fills','max_inventory','fees']:
            if abs(row[key]-finite(prior[key]))>1e-5:raise ValueError('baseline execution mismatch')
    outcomes=[]
    for fee in fees:
        for latency in latencies:
            for strategy in ['fixed','inventory','signal']:
                for fill in ['touch','through','queue']:
                    outcome=aggregate(frames,replace(settings,fee_bps=fee,latency=latency),strategy,fill)
                    outcomes.append(dict(fee_bps=fee,latency_events=latency,**outcome))
    source='SYNTHETIC DEMONSTRATION' if obj['source']=='synthetic' else 'USER-PROVIDED CSV — NOT INDEPENDENTLY VERIFIED'
    lines=['# MarketLab research report','',source,'',
           'Offline simulation only. No actual orders were placed. These results do not establish real-world profitability.','',
           'Dataset SHA-256: '+obj['dataset_sha256'],
           f"Normalized snapshots: {bounded(obj['audit']['rows'],100,5000,'rows')}. Split sample counts: {safe(obj['sample_counts'])}.",
           f"Train: {safe(splits['train'])}; validation: {safe(splits['validation'])}; test: {safe(splits['test'])}.",'',
           '## Prediction evaluation','',
           'Entire sessions are chronological and disjoint. Features are causal; labels stay inside each session. Scaling is fitted on training sessions only. C is selected on validation log loss from 0.1, 1 and 10. The chosen model remains fitted to training data. Test evaluation is held out within this run; repeated exploration on these sessions is not a fresh holdout.','',
           '| Model | Macro F1 | Log loss | Brier | Calibration error |',
           '| --- | ---: | ---: | ---: | ---: |']
    for name in ['majority','imbalance','logistic']:
        p=obj['predictions'][name]
        values=[finite(p[k],0,100) for k in ['macro_f1','log_loss','brier','calibration_error']]
        lines.append('| '+name+' | '+' | '.join(f'{v:.6f}' for v in values)+' |')
    lines+=['',f"Validation-selected C: {finite(obj['selected_C'],.1,10)}.",'',
            '## Strategy comparison','',
            f"Fee: {settings.fee_bps} bps; latency: {settings.latency} events; position limit: {settings.position_limit}; tick value: {settings.tick_value} cash units.",
            'P&L and drawdown are cash units, not returns on invested capital. Prediction quality and simulated execution outcomes answer different questions.','',
            '| Strategy | Fill | Net P&L | Drawdown | Fills | Max inventory | Fees |',
            '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for r in baseline:lines.append(f"| {r['strategy']} | {r['fill']} | {r['pnl']:.6f} | {r['drawdown']:.6f} | {r['fills']} | {r['max_inventory']} | {r['fees']:.6f} |")
    lines+=['','## Execution sensitivity','',
            'The following scenarios reuse the same frozen test signals and snapshots. Models are not retrained. Compare strategies under the same fill assumption; no profitable strategy or best scenario is selected. This is exploratory sensitivity analysis on the existing test sessions, not an independent validation.','',
            '| Fee bps | Latency events | Strategy | Fill | Net P&L | Drawdown | Fills |',
            '| ---: | ---: | --- | --- | ---: | ---: | ---: |']
    for r in outcomes:lines.append(f"| {r['fee_bps']} | {r['latency_events']} | {r['strategy']} | {r['fill']} | {r['pnl']:.6f} | {r['drawdown']:.6f} | {r['fills']} |")
    lines+=['','## Limitations','',
            '- Synthetic imbalance persistence is designed into the generator. Predictive results on synthetic data are not a market discovery.',
            '- Imported snapshots and trade-side labels are not independently authenticated. Users must have rights to their input data.',
            '- Touch is optimistic; through requires strictly better observed trade prices; queue additionally requires trade quantity above decision-time displayed depth. None reconstructs true queue position.',
            '- Quotes are cancel/replaced each activation, one unit per side. Latency is measured in events, not measured network delay.',
            '- Inventory is marked at each session’s final midpoint and then reset, with no liquidation cost. Own impact, funding, capital, margin, outages and partial queue depletion are omitted.',
            '- Signals are zero for each session’s 10-event warmup. Prediction scoring excludes events without future labels; replay includes them. Markouts clip at session end.',
            '- No annualized returns, independent-row significance, live trading readiness or real-world profitability claim is made.',
            '- Floating-point research accounting is approximate; the separate matching engine uses exact integer ticks and quantities.','']
    return {'schema_version':'1.0','dataset_sha256':obj['dataset_sha256'],'test_frame_sha256':digest(frames),
            'frozen_signal_sha256':digest([r['signal'] for r in frames]),'baseline':baseline,
            'sensitivity':{'fees_bps':fees,'latencies':latencies,'rows':outcomes,'model_retrained':False},
            'markdown':'\n'.join(lines)}

if __name__ == '__main__':
    launch(main)
