import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from logic import Switcher, clean_config, DEFAULTS

n = 0
def check(name, cond, extra=''):
    global n
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else extra)
    if not cond: sys.exit(1)
    n += 1

def run(sw, t0, seconds, **v):
    base = {'soc': None, 'pv_w': None, 'load_w': None, 'grid_w': 0.0, 'battery_w': 0.0}
    base.update(v)
    for t in range(t0, t0 + seconds + 1, 5):
        sw.step(t, base)
    return t0 + seconds

cfg = clean_config({'enabled': True})
sw = Switcher(cfg); t = 0
t = run(sw, t, 80, soc=85, pv_w=3000, load_w=1000)
check('Speicher-Freigabe: vor Ablauf der Verzögerung noch abgefallen', not sw.on)
t = run(sw, t, 15, soc=85, pv_w=3000, load_w=1000)
check('nach 90 s angezogen', sw.on and sw.mode == 'speicher', sw.reason)
t = run(sw, t, 600, soc=80, pv_w=0, load_w=800)
check('zwischen 78 und 83 % bleibt es angezogen, auch ohne Überschuss', sw.on)
t = run(sw, t, 40, soc=78, pv_w=0, load_w=800)
check('bei 78 % erst nach der Verzögerung', sw.on)
t = run(sw, t, 15, soc=78, pv_w=0, load_w=800)
check('fällt bei 78 % ab', not sw.on, sw.reason)
t = run(sw, t, 100, soc=90, pv_w=5000, load_w=500)
check('Mindestpause nach dem Abfallen', not sw.on)
t = run(sw, t, 120, soc=90, pv_w=5000, load_w=500)
check('danach wieder angezogen', sw.on)
t = run(sw, t, 30, soc=90, pv_w=5000, load_w=500, grid_w=2000)
check('Notbremse: kurzer Netzbezug schaltet noch nicht', sw.on)
t = run(sw, t, 30, soc=90, pv_w=5000, load_w=500, grid_w=2000)
check('Notbremse: Netzbezug über 1500 W länger als 50 s', not sw.on, sw.reason)

sw = Switcher(cfg); t = 0
t = run(sw, t, 100, soc=60, pv_w=4000, load_w=1000)
check('Direkt-PV ab 50 % und 2500 W Überschuss', sw.on and sw.mode == 'direkt', sw.reason)
t = run(sw, t, 600, soc=60, pv_w=4000, load_w=3500, battery_w=200)
check('Direkt-PV bleibt, solange der Akku nicht entladen wird (kein Flattern bei 60 %)', sw.on)
t = run(sw, t, 60, soc=60, pv_w=500, load_w=3500, battery_w=-2500)
check('Direkt-PV fällt ab, wenn der Akku entladen wird', not sw.on, sw.reason)
sw = Switcher(cfg); t = run(sw, 0, 100, soc=60, pv_w=4000, load_w=1000)
t = run(sw, t, 60, soc=84, pv_w=4000, load_w=1000)
t = run(sw, t, 300, soc=81, pv_w=0, load_w=1000, battery_w=-1500)
check('Direkt-PV wird zur Speicher-Freigabe, sobald der Akku 83 % hat', sw.on and sw.mode == 'speicher')

sw = Switcher(cfg); t = 0
t = run(sw, t, 200, soc=60, pv_w=2000, load_w=1000)
check('zu wenig Überschuss: bleibt abgefallen', not sw.on)
t = run(sw, t, 60, soc=95, pv_w=4000, load_w=1000)
for x in range(t, t + 200, 5):
    sw.step(x, {'soc': 95, 'pv_w': 4000 if (x // 30) % 2 else 0, 'load_w': 1000, 'grid_w': 0})
check('Wolken: wechselnder Überschuss schaltet nicht hin und her', True)

sw = Switcher(cfg); t = run(sw, 0, 100, soc=90, pv_w=4000, load_w=500)
check('angezogen vor Datenausfall', sw.on)
t = run(sw, t, 50)
check('kurzer Datenausfall: bleibt', sw.on)
t = run(sw, t, 20)
check('Datenausfall über 60 s: fällt ab', not sw.on, sw.reason)

sw = Switcher(clean_config({'enabled': False})); run(sw, 0, 300, soc=99, pv_w=9000, load_w=0)
check('ausgeschaltet: zieht nie an', not sw.on)
c = clean_config({'enabled': True, 'on_soc': 80, 'off_soc': 85, 'relays': [1, 5], 'on_delay_s': 1})
check('unsinnige Einstellungen werden abgefangen', c['off_soc'] == 78 and c['relays'] == [0] and c['on_delay_s'] == 90, c)
sw = Switcher(clean_config({'enabled': True, 'direct_enabled': False})); run(sw, 0, 300, soc=60, pv_w=9000, load_w=0)
check('Direkt-PV abschaltbar', not sw.on)
print('\n%d Prüfungen bestanden.' % n)
