# Additional package bounds; original marketlab.data validation remains in use.
import re

def dataset(obj):
    source = obj.get('source', 'synthetic')
    seed = bounded(obj.get('seed', 42), 0, 1000000, 'seed')
    if source == 'synthetic':
        if 'csv' in obj:
            raise ValueError('CSV is incompatible with synthetic mode')
        sessions = bounded(obj.get('sessions', 8), 5, 20, 'sessions')
        events = bounded(obj.get('events', 120), 40, 500, 'events')
        if sessions * events > 5000:
            raise ValueError('at most 5000 snapshots per research request')
        rows = synthetic(seed, sessions, events)
    elif source == 'csv':
        if 'sessions' in obj or 'events' in obj:
            raise ValueError('generation settings are incompatible with CSV mode')
        text = obj.get('csv')
        if not isinstance(text, str) or '\x00' in text:
            raise ValueError('CSV must be UTF-8 text without nulls')
        rows = read_csv(text)
        if len(rows) > 5000:
            raise ValueError('at most 5000 snapshots')
    else:
        raise ValueError('source must be synthetic or csv')
    for row in rows:
        for key in ['session', 'symbol']:
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]*', row[key]):
                raise ValueError('session and symbol must use safe identifiers')
    validate(rows)
    return rows, source, seed
