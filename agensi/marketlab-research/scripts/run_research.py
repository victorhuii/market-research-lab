# Copyright 2026 Victor Hui. MIT.
import csv, io, math, json, hashlib
from collections import Counter, defaultdict
import re
from dataclasses import asdict, dataclass
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FIELDS = ['session', 'timestamp', 'symbol', 'bid', 'ask', 'bid_size', 'ask_size', 'trade_price', 'trade_quantity', 'trade_side']

INTEGER_FIELDS = ['timestamp', 'bid', 'ask', 'bid_size', 'ask_size', 'trade_price', 'trade_quantity']

def validate(rows):
    if not 100 <= len(rows) <= 50000:
        raise ValueError('dataset must contain 100 to 50000 rows')
    symbols = set()
    completed, previous_session, previous_time = set(), None, None
    gaps = []
    counts = Counter()
    for n, row in enumerate(rows, 2):
        if not isinstance(row.get('session'), str) or not row['session'].strip() or len(row['session']) > 100:
            raise ValueError(f'row {n}: session must be a nonempty string up to 100 characters')
        if not isinstance(row.get('symbol'), str) or not row['symbol'].strip() or len(row['symbol']) > 30:
            raise ValueError(f'row {n}: invalid symbol')
        for key in INTEGER_FIELDS:
            if type(row.get(key)) is not int or not 0 <= row[key] <= 10**15:
                raise ValueError(f'row {n}: {key} must be a nonnegative integer <= 10^15')
        if row['bid'] <= 0 or row['ask'] <= row['bid'] or min(row['bid_size'], row['ask_size']) <= 0:
            raise ValueError(f'row {n}: need positive depth and 0 < bid < ask')
        if row.get('trade_side') not in ('buy', 'sell', 'none'):
            raise ValueError(f'row {n}: trade_side must be buy, sell or none (aggressor side)')
        if (row['trade_side'] == 'none' and (row['trade_quantity'] or row['trade_price'])) or (row['trade_side'] != 'none' and min(row['trade_quantity'], row['trade_price']) <= 0):
            raise ValueError(f'row {n}: inconsistent trade fields')
        session = row['session']
        if session != previous_session:
            if session in completed:
                raise ValueError(f'row {n}: sessions must be contiguous and chronological')
            if previous_session is not None:
                completed.add(previous_session)
        if previous_time is not None and row['timestamp'] <= previous_time:
            raise ValueError(f'row {n}: timestamps must strictly increase across the entire file')
        if session == previous_session:
            gaps.append(row['timestamp'] - previous_time)
        previous_session, previous_time = session, row['timestamp']
        symbols.add(row['symbol'])
        counts[session] += 1
    if len(symbols) != 1:
        raise ValueError('this release supports exactly one symbol')
    if len(counts) < 5 or min(counts.values()) < 30:
        raise ValueError('need at least five sessions, each with at least 30 events')
    typical_gap = sorted(gaps)[len(gaps) // 2]
    return dict(rows=len(rows), symbol=next(iter(symbols)), sessions=dict(counts),
                typical_interval_ms=typical_gap, large_gaps=sum(g > typical_gap * 5 for g in gaps),
                missingness=0, duplicate_timestamps=0, crossed_books=0,
                units='integer price ticks; integer quantity units; epoch or relative milliseconds',
                note='Gaps > 5× median are flagged. No imputation. Event horizons vary in wall-clock duration.')

def write_csv(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()

LABELS = [-1, 0, 1]

FEATURES = ['spread', 'imbalance', 'return_1', 'return_5', 'volatility_10', 'signed_trade_quantity']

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

def feature_rows(rows, horizon, include_unlabeled=False):
    result = []
    grouped = defaultdict(list)
    for index, row in enumerate(rows):
        grouped[row['session']].append((index, row))
    for session, values in grouped.items():
        mids = np.array([(r['bid'] + r['ask']) / 2 for _, r in values])
        for i in range(10, len(values) if include_unlabeled else len(values) - horizon):
            index, r = values[i]
            features = [r['ask'] - r['bid'], (r['bid_size'] - r['ask_size']) / (r['bid_size'] + r['ask_size']),
                        mids[i] - mids[i-1], mids[i] - mids[i-5], float(np.std(np.diff(mids[i-10:i+1]))),
                        r['trade_quantity'] * (1 if r['trade_side'] == 'buy' else -1 if r['trade_side'] == 'sell' else 0)]
            has_label = i + horizon < len(values)
            result.append(dict(index=index, session=session, timestamp=r['timestamp'],
                               label_end=values[i+horizon][1]['timestamp'] if has_label else None,
                               x=features, y=int(np.sign(mids[i+horizon] - mids[i])) if has_label else None))
    return result

def chronological_split(examples):
    sessions = list(dict.fromkeys(e['session'] for e in examples))
    train_end = max(1, int(len(sessions) * .6))
    val_end = max(train_end + 1, int(len(sessions) * .8))
    groups = [sessions[:train_end], sessions[train_end:val_end], sessions[val_end:]]
    if not all(groups):
        raise ValueError('not enough sessions for train, validation and test')
    parts = [[e for e in examples if e['session'] in group] for group in groups]
    # Explicit horizon purging, including for future alternate splitting policies.
    for i in (0, 1):
        boundary = min(e['timestamp'] for e in parts[i+1])
        parts[i] = [e for e in parts[i] if e['label_end'] < boundary]
    return parts, dict(zip(['train', 'validation', 'test'], groups))

def probabilities(model, x):
    raw = model.predict_proba(x)
    p = np.full((len(x), 3), 1e-12)
    for j, label in enumerate(model.classes_):
        p[:, LABELS.index(int(label))] = raw[:, j]
    return p / p.sum(axis=1, keepdims=True)

def metrics(y, p):
    prediction = np.array(LABELS)[np.argmax(p, axis=1)]
    truth = np.array([[int(v == label) for label in LABELS] for v in y])
    confidence = np.max(p, axis=1)
    correct = prediction == y
    bins = []
    ece = 0.0
    for lo, hi in zip(np.linspace(0, 1, 6)[:-1], np.linspace(0, 1, 6)[1:]):
        mask = (confidence >= lo) & (confidence < hi if hi < 1 else confidence <= hi)
        if mask.any():
            accuracy, mean = float(correct[mask].mean()), float(confidence[mask].mean())
            bins.append(dict(confidence=mean, accuracy=accuracy, count=int(mask.sum())))
            ece += abs(accuracy - mean) * mask.mean()
    return dict(macro_f1=float(f1_score(y, prediction, labels=LABELS, average='macro', zero_division=0)),
                log_loss=float(log_loss(y, p, labels=LABELS)), brier=float(np.mean(np.sum((p-truth)**2, axis=1))),
                calibration_error=float(ece), calibration=bins,
                confusion=confusion_matrix(y, prediction, labels=LABELS).tolist(),
                classes=classification_report(y, prediction, labels=LABELS, target_names=['down', 'flat', 'up'], output_dict=True, zero_division=0))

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
                mean_markout=float(np.mean([e['markout'] for e in executions])) if executions else None,
                curve=curve, executions=executions)

def run(settings=None, rows=None, source='synthetic'):
    settings = settings or Settings()
    settings.check()
    if rows is None: raise ValueError('prepared rows required')
    audit = validate(rows)
    examples = feature_rows(rows, settings.horizon)
    (train, val, test), splits = chronological_split(examples)
    xtrain, ytrain = np.array([e['x'] for e in train]), np.array([e['y'] for e in train])
    if len(set(ytrain)) < 2:
        raise ValueError('training sessions need at least two price-movement classes')
    xval, yval = np.array([e['x'] for e in val]), np.array([e['y'] for e in val])
    xtest, ytest = np.array([e['x'] for e in test]), np.array([e['y'] for e in test])
    trials, candidates = [], []
    for c in [.1, 1., 10.]:
        model = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=500, random_state=settings.seed))
        model.fit(xtrain, ytrain)
        loss = float(log_loss(yval, probabilities(model, xval), labels=LABELS))
        trials.append(dict(C=c, validation_log_loss=loss))
        candidates.append(model)
    best_index = min(range(len(trials)), key=lambda i: trials[i]['validation_log_loss'])
    model = candidates[best_index]
    counts = np.array([sum(ytrain == label) for label in LABELS]) + 1
    majority = np.tile(counts / counts.sum(), (len(test), 1))
    imbalance = np.array([[.65, .25, .1] if e['x'][1] < -.2 else [.1, .25, .65] if e['x'][1] > .2 else [.15, .7, .15] for e in test])
    model_p = probabilities(model, xtest)
    predictions = {'majority': metrics(ytest, majority), 'imbalance': metrics(ytest, imbalance), 'logistic': metrics(ytest, model_p)}
    inference = [e for e in feature_rows(rows, settings.horizon, include_unlabeled=True) if e['session'] in splits['test']]
    inference_p = probabilities(model, np.array([e['x'] for e in inference]))
    signal_map = {e['index']: float(p[2]-p[0]) for e, p in zip(inference, inference_p)}
    test_rows = [r for r in rows if r['session'] in splits['test']]
    global_indices = [i for i, r in enumerate(rows) if r['session'] in splits['test']]
    grouped = defaultdict(list)
    for i, r in zip(global_indices, test_rows):
        grouped[r['session']].append((i, r))
    strategies = []
    for strategy in ['fixed', 'inventory', 'signal']:
        for fill in ['touch', 'through', 'queue']:
            sessions, curve, total = [], [], 0.
            for session, values in grouped.items():
                result = replay([r for _, r in values], [signal_map.get(i, 0.) for i, _ in values], settings, strategy, fill)
                curve.extend([{**p, 'equity': round(p['equity'] + total, 6)} for p in result.pop('curve')])
                result.pop('executions')
                total += result['pnl']
                sessions.append(dict(session=session, **result))
            equity = np.array([p['equity'] for p in curve])
            peak = np.maximum.accumulate(np.r_[0, equity])[1:]
            opportunities = sum(s['opportunities'] for s in sessions)
            fills = sum(s['fills'] for s in sessions)
            strategies.append(dict(strategy=strategy, fill=fill, pnl=round(total, 6),
                                   drawdown=float(np.max(peak - equity)), fills=fills, fill_rate=fills/max(1, opportunities),
                                   max_inventory=max(s['max_inventory'] for s in sessions),
                                   turnover=sum(s['turnover'] for s in sessions), fees=sum(s['fees'] for s in sessions),
                                   sessions=sessions, curve=curve))
    frames = []
    pmap = {e['index']: p.tolist() for e, p in zip(inference, inference_p)}
    for i, r in zip(global_indices, test_rows):
        frames.append({**r, 'mid': (r['bid']+r['ask']) / 2, 'probabilities': pmap.get(i), 'signal': signal_map.get(i, 0.)})
    return dict(source=source, synthetic=source == 'synthetic', settings=asdict(settings), audit=audit,
                dataset_sha256=hashlib.sha256(write_csv(rows).encode()).hexdigest(),
                splits=splits, sample_counts=dict(train=len(train), validation=len(val), test=len(test)),
                features=FEATURES, labels=['down', 'flat', 'up'], model_selection=trials,
                selected_C=trials[best_index]['C'], predictions=predictions,
                per_session_predictions=[dict(session=s, **metrics(ytest[[e['session'] == s for e in test]], model_p[[e['session'] == s for e in test]])) for s in splits['test']],
                strategies=strategies, frames=frames,
                limitations=['Synthetic demo does not establish real market profitability.' if source == 'synthetic' else 'Imported snapshots are not independently verified market data.',
                             'Top-of-book depth cannot identify exact queue position or own market impact.',
                             'One unit per quote; each activation cancels/replaces the prior quote; latency is in events.',
                             'Session P&L is marked at final midpoint; inventory resets between sessions without liquidation cost.',
                             'Signals are zero during the 10-event warmup. Final unlabeled events receive forecasts but are excluded from prediction scoring. No annualization or independent-row significance claims.',
                             'Post-fill markout clips to session end when the full horizon is unavailable.'])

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
