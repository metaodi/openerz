#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare two OpenERZ API deployments route by route

Sends the same requests to both base URLs and compares status code,
content type, redirect target and body (JSON exactly, ICS without DTSTAMP).

Usage:
  compare_api.py <base-a> <base-b> [--report <path>] [--window <start>:<end>]
  compare_api.py (-h | --help)

Options:
  -h, --help              Show this screen.
  --report <path>         Write a markdown report to this file.
  --window <start>:<end>  Date window used for the per-region calendar requests
                          [default: 2026-01-01:2026-12-31].

Example:
  compare_api.py https://openerz.metaodi.ch https://openerz.fly.dev --report report.md
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from docopt import docopt


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(base, path):
    url = base.rstrip('/') + path
    req = urllib.request.Request(url, headers={'User-Agent': 'openerz-compare-api'})
    try:
        with OPENER.open(req, timeout=60) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # network errors
        return None, {}, str(e).encode()


def normalize_location(headers, base):
    loc = headers.get('Location') or headers.get('location')
    if not loc:
        return None
    parsed = urllib.parse.urlparse(loc)
    # compare redirects by path only, host and scheme differ between deployments
    return parsed.path + (('?' + parsed.query) if parsed.query else '')


def content_type(headers):
    return (headers.get('Content-Type') or headers.get('content-type') or '').split(';')[0]


def first_json_diff(a, b, path='$'):
    if type(a) is not type(b):
        return f"{path}: {json.dumps(a, ensure_ascii=False)[:120]} != {json.dumps(b, ensure_ascii=False)[:120]}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}: only in {'A' if k in a else 'B'}"
            d = first_json_diff(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_json_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    if a != b:
        return f"{path}: {json.dumps(a, ensure_ascii=False)[:120]} != {json.dumps(b, ensure_ascii=False)[:120]}"
    return None


def ics_lines(body):
    text = body.decode('utf-8', errors='replace').replace('\r\n ', '').replace('\r\n', '\n')
    return [line for line in text.split('\n') if not line.startswith('DTSTAMP')]


def normalize_json(doc):
    # the OpenAPI spec contains the server URL, which differs between deployments
    if isinstance(doc, dict) and 'openapi' in doc:
        doc = dict(doc)
        doc.pop('servers', None)
    return doc


def same_rows_other_order(ja, jb):
    """True if both results contain the same rows, only in a different order"""
    if not (isinstance(ja, dict) and isinstance(jb, dict)):
        return False
    if ja.get('_metadata') != jb.get('_metadata') or not isinstance(ja.get('result'), list):
        return False
    key = lambda r: json.dumps(r, sort_keys=True, ensure_ascii=False)  # noqa: E731
    return sorted(map(key, ja['result'])) == sorted(map(key, jb.get('result', [])))


def ics_events(lines):
    events, current = [], None
    for line in lines:
        if line == 'BEGIN:VEVENT':
            current = []
        elif line == 'END:VEVENT' and current is not None:
            events.append('\n'.join(current))
            current = None
        elif current is not None:
            current.append(line)
    return sorted(events)


def compare_body(ct, body_a, body_b):
    if body_a == body_b:
        return None
    if ct == 'application/json':
        try:
            ja, jb = normalize_json(json.loads(body_a)), normalize_json(json.loads(body_b))
        except ValueError:
            return 'body differs (invalid JSON)'
        if ja == jb:
            return None
        if same_rows_other_order(ja, jb):
            return 'ORDER: same rows, different order'
        return first_json_diff(ja, jb)
    if ct == 'text/calendar':
        la, lb = ics_lines(body_a), ics_lines(body_b)
        if la == lb:
            return None
        if ics_events(la) == ics_events(lb):
            return 'ORDER: same events, different order'
        ea, eb = la.count('BEGIN:VEVENT'), lb.count('BEGIN:VEVENT')
        for i, (x, y) in enumerate(zip(la, lb)):
            if x != y:
                return f"events {ea} vs {eb}, first diff line {i}: {x[:80]!r} != {y[:80]!r}"
        return f"events {ea} vs {eb}, length {len(la)} != {len(lb)}"
    return f"body differs ({len(body_a)} vs {len(body_b)} bytes)"


def build_cases(base, window):
    start, end = window.split(':')
    w = f"start={start}&end={end}"

    status, _, body = fetch(base, '/api/parameter/regions')
    regions = json.loads(body)['result'] if status == 200 else []

    cases = [
        # meta / docs / static
        ('meta', '/isalive'),
        ('meta', '/'),
        ('meta', '/doc'),
        ('meta', '/api'),
        ('meta', '/does/not/exist'),
        ('meta', '/documentation'),
        ('meta', '/openapi.json'),
        ('meta', '/swagger.json'),
        ('meta', '/apis.json'),
        ('meta', '/favicon.ico'),
        ('meta', '/static/'),
        # parameters
        ('param', '/api/parameter/regions'),
        ('param', '/api/parameter/types'),
        ('param', '/api/parameter/areas'),
        ('param', '/api/parameter/types?region=xyz'),
        ('param', '/api/parameter/areas?region=xyz'),
        # stations
        ('station', '/api/stations'),
        ('station', '/api/stations.json'),
        ('station', '/api/stations.xml'),
        ('station', '/api/stations?zip=8800'),
        ('station', '/api/stations?zip=abc'),
        ('station', '/api/stations?region=xyz'),
        ('station', '/api/stations?name=Bahnhof'),
        ('station', '/api/stations?name=%5EBahnhof'),
        ('station', '/api/stations?station=Bahnhof'),
        ('station', '/api/stations?glass=true&region=zurich'),
        ('station', '/api/stations?oil=true'),
        ('station', '/api/stations?textile=false&metal=true'),
        ('station', '/api/stations?sort=name:desc'),
        ('station', '/api/stations?sort=zip,name'),
        ('station', '/api/stations?sort=zip:desc,name:asc'),
        ('station', '/api/stations?sort=xyz'),
        ('station', '/api/stations?sort=name:sideways'),
        ('station', '/api/stations?limit=5&offset=5'),
        ('station', '/api/stations?limit=0'),
        ('station', '/api/stations?limit=1.5'),
        ('station', '/api/stations?offset=-1'),
        # calendar: README examples
        ('calendar', '/api/calendar.json?zip=8038&types=organic&sort=date:desc&offset=0&limit=0&lang=de'),
        ('calendar', '/api/calendar.ics?zip=8800&area=b&types=cardboard&types=paper&sort=date&offset=0&limit=0&lang=de'),
        ('calendar', '/api/calendar.json?region=basel&area=f&types=bulky_goods&types=incombustibles&sort=date'),
        # calendar: parameters
        ('calendar', '/api/calendar'),
        ('calendar', '/api/calendar.json'),
        ('calendar', '/api/calendar.xml'),
        ('calendar', f'/api/calendar.json?zip=8038&{w}'),
        ('calendar', f'/api/calendar.ics?zip=8038&{w}'),
        ('calendar', f'/api/calendar.json?zip=8800&area=B&{w}'),
        ('calendar', f'/api/calendar.json?zip=8800&area=b&{w}'),
        ('calendar', f'/api/calendar.json?region=zurich&station=Bahnhof&{w}'),
        ('calendar', f'/api/calendar.json?region=zurich&types=mobile&{w}'),
        ('calendar', f'/api/calendar.json?region=zurich&types=paper&types=cardboard&{w}'),
        ('calendar', '/api/calendar.json?region=thalwil&start=2026-06-01'),
        ('calendar', '/api/calendar.json?region=thalwil&end=2026-02-01'),
        ('calendar', '/api/calendar.json?region=thalwil&start=foo'),
        ('calendar', '/api/calendar.json?region=thalwil&types=foo'),
        ('calendar', f'/api/calendar.json?region=thalwil&sort=date&{w}'),
        ('calendar', f'/api/calendar.json?region=thalwil&sort=date:asc,type&{w}'),
        ('calendar', f'/api/calendar.json?region=thalwil&sort=area:desc,date&{w}'),
        ('calendar', f'/api/calendar.json?region=thalwil&sort=xyz&{w}'),
        ('calendar', f'/api/calendar.json?region=thalwil&limit=10&offset=20&{w}'),
        ('calendar', f'/api/calendar.json?region=thalwil&limit=0&{w}'),
        ('calendar', '/api/calendar.json?region=xyz'),
        ('calendar', '/api/calendar.json?zip=abc'),
    ]
    for lang in ['de', 'en', 'fr', 'it']:
        cases.append(('calendar', f'/api/calendar.ics?zip=8038&types=paper&lang={lang}&{w}'))

    for region in regions:
        cases.append(('region', f'/api/parameter/types?region={region}'))
        cases.append(('region', f'/api/parameter/areas?region={region}'))
        cases.append(('region', f'/api/stations.json?region={region}'))
        cases.append(('region', f'/api/calendar.json?region={region}&limit=0&{w}'))
        cases.append(('region', f'/api/calendar.ics?region={region}&limit=0&{w}'))
    return cases


def compare_case(base_a, base_b, case):
    group, path = case
    sa, ha, ba = fetch(base_a, path)
    sb, hb, bb = fetch(base_b, path)
    diffs = []
    if sa != sb:
        diffs.append(f"status {sa} != {sb}")
    cta, ctb = content_type(ha), content_type(hb)
    if cta != ctb:
        diffs.append(f"content-type {cta!r} != {ctb!r}")
    la, lb = normalize_location(ha, base_a), normalize_location(hb, base_b)
    if la != lb:
        diffs.append(f"redirect {la!r} != {lb!r}")
    if sa == sb and cta == ctb:
        d = compare_body(cta, ba, bb)
        if d:
            diffs.append(d)
    return {'group': group, 'path': path, 'status': (sa, sb), 'diffs': diffs}


def write_report(results, base_a, base_b, path):
    same = [r for r in results if not r['diffs']]
    lines = [
        '# OpenERZ API comparison', '',
        f'* A: {base_a}', f'* B: {base_b}',
        f'* {len(results)} requests, {len(same)} identical, {len(results) - len(same)} different', '',
        '| Group | Request | Status A/B | Difference |', '|---|---|---|---|',
    ]
    for r in results:
        if r['diffs']:
            diff = '; '.join(r['diffs']).replace('|', '\\|')
            lines.append(f"| {r['group']} | `{r['path']}` | {r['status'][0]}/{r['status'][1]} | {diff} |")
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    args = docopt(__doc__)
    base_a, base_b = args['<base-a>'], args['<base-b>']
    cases = build_cases(base_a, args['--window'])

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda c: compare_case(base_a, base_b, c), cases))

    def kind(r):
        if not r['diffs']:
            return 0
        return 1 if all(d.startswith('ORDER:') for d in r['diffs']) else 2

    by_group = {}
    for r in results:
        g = by_group.setdefault(r['group'], [0, 0, 0])
        g[kind(r)] += 1
    print(f"{len(results)} requests")
    for g, (same, order, diff) in by_group.items():
        print(f"  {g:10s} identical {same:4d}  only order {order:4d}  different {diff:4d}")
    for r in results:
        if r['diffs']:
            print(f"- {r['path']} [{r['status'][0]}/{r['status'][1]}]: {'; '.join(r['diffs'])}")

    if args['--report']:
        write_report(results, base_a, base_b, args['--report'])
    sys.exit(0 if all(not r['diffs'] for r in results) else 1)


if __name__ == '__main__':
    main()
