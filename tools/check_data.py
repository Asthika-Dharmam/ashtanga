#!/usr/bin/env python3
"""Gate a data refresh: refuse data/ built from a panchaanga that lost the festivals this app shows.

  python3 tools/check_data.py --new data [--old "$RUNNER_TEMP/data.before"]

The Ashtanga pages' festivals (devI-parvas, pancha-parvas, dasha-mahAvidyA jayantIs, navarAtras) and
the panchanga pages' come from jyotisham/adyatithi, through the panchaanga's data and its
repos.json: a change in adyatithi (a renamed folder, a format jyotisha does not read; it moved from
TOML to Markdown at 8ff2918) can drop them without any error anywhere. Fails (exit 1) when, for a
city and Kali year:
  * not all 12 devI-parvas fall, a pancha-parva falls fewer than 10 times, or fewer than 9 of the 10
    dasha-mahAvidyA jayantIs fall;
  * a navarAtra (NAVARATRA in build_data.py) is absent from all of a city's years;
  * with --old, the Ashtanga-page or panchanga-page festival count fell by more than 5 %.
Standard library only.
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAVARATRA = ('vasantanavarAtra', 'vArAhI-navarAtra', 'zarannavarAtra', 'zyAmaLAnavarAtra')


def year_counts(path):
  d = json.load(open(path, encoding='utf-8'))
  fa, fp = [], 0
  for day in d['days']:
    fa += [k.split('#')[0] for k in day.get('fa', [])]
    fp += len(day.get('fp', []))
  return fa, fp


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('--new', required=True)
  ap.add_argument('--old')
  ap.add_argument('--max-drop', type=float, default=0.05)
  args = ap.parse_args()
  errors = []
  by_city = {}
  for path in sorted(glob.glob(os.path.join(args.new, 'c', '*', '*.json'))):
    city, kali = path.split(os.sep)[-2], os.path.basename(path)[:-5]
    fa, fp = year_counts(path)
    keys = set(fa)
    by_city.setdefault(city, set()).update(keys)
    where = f'{city} {kali}'
    dp = {k for k in keys if k.startswith('devi-parva-')}
    if len(dp) < 12:
      errors.append(f'{where}: {len(dp)} of the 12 devI-parvas')
    for i in range(1, 5):
      n = fa.count(f'pancha-parva-{i}')
      if n < 10:
        errors.append(f'{where}: pancha-parva-{i} falls {n} times')
    jay = {k for k in keys if k.endswith('~jayantI')}
    if len(jay) < 9:
      errors.append(f'{where}: {len(jay)} dasha-mahAvidyA jayantIs')
    if args.old:
      old = os.path.join(args.old, 'c', city, kali + '.json')
      if os.path.exists(old):
        ofa, ofp = year_counts(old)
        for what, o, n in (('Ashtanga-page festivals', len(ofa), len(fa)), ('panchanga-page festivals', ofp, fp)):
          if o and n < o * (1 - args.max_drop):
            errors.append(f'{where}: {what} {o} -> {n}')
    print(f'{where}: {len(fa)} Ashtanga-page, {fp} panchanga-page festivals')
  if not by_city:
    errors.append(f'no city data under {args.new}')
  for city, keys in sorted(by_city.items()):
    for p in NAVARATRA:
      if not any(k.startswith(p) for k in keys):
        errors.append(f'{city}: no {p} in any year')
  for e in errors:
    print('ERROR:', e)
  print('OK' if not errors else f'{len(errors)} problem(s): not committing this refresh')
  return 1 if errors else 0


if __name__ == '__main__':
  sys.exit(main())
