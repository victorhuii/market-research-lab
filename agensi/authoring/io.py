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
