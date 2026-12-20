#!/bin/bash
# Zeigt, was die Umschaltung gerade tut.
cd "$( dirname -- "${BASH_SOURCE[0]}" )" && python3 - <<'PY'
import json
try:
    s = json.load(open('status.json', encoding='utf-8'))
except Exception:
    print('Noch kein Zustand vorhanden - läuft der Dienst?'); raise SystemExit
w = lambda v: '–' if v is None else '%d W' % round(v)
print('Stand:        %s (Version %s)' % (s['time'], s['version']))
print('Umschaltung:  %s%s' % ('eingeschaltet' if s['enabled'] else 'AUSGESCHALTET', ', nur Probelauf (Relais werden nicht geschaltet)' if s['dry_run'] else ''))
print('Schütz:       %s' % ('ANGEZOGEN – Strom aus der Anlage' if s['on'] else 'abgefallen – eigener Netzanschluss'))
print('Grund:        %s' % s['reason'])
if s.get('problem'): print('STÖRUNG:      %s' % s['problem'])
print('Akku:         %s' % ('–' if s['soc'] is None else '%d %%' % s['soc']))
print('Überschuss:   %s   (PV %s, Verbrauch %s)' % (w(s['surplus_w']), w(s['pv_w']), w(s['load_w'])))
print('Netz:         %s   Akku-Leistung: %s' % (w(s['grid_w']), w(s['battery_w'])))
PY
