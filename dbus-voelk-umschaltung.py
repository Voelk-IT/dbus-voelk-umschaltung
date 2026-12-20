#!/usr/bin/env python3
"""dbus-voelk-umschaltung: haelt ueber die Relais des GX-Geraets ein Schuetz angezogen,
solange ein Mieter/Nachbar Strom aus der Anlage bekommen darf (Akkustand, PV-Ueberschuss,
Netzbezug). Faellt im Zweifel ab: beim Beenden, bei fehlenden Werten, bei jedem Fehler.

Einstellungen: im Menue des GX-Geraets (Dienst com.victronenergy.voelkumschaltung) oder in
config.json im selben Ordner. Zustand: status.json bzw. ./status.sh.
"""
import json
import logging
import os
import signal
import sys
import time

from logic import Switcher, clean_config, surplus_w

VERSION = '1.0.0'
HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, 'config.json')
STATUS = os.path.join(HERE, 'status.json')
SYSTEM = 'com.victronenergy.system'
SETTINGS = 'com.victronenergy.settings'
FUNCTION_PATHS = {0: '/Settings/Relay/Function', 1: '/Settings/Relay/1/Function'}
MANUAL = 2
INTERVAL = 5

log = logging.getLogger('umschaltung')


def load_config():
    try:
        with open(CONFIG, encoding='utf-8') as f:
            return clean_config(json.load(f))
    except FileNotFoundError:
        return clean_config({})
    except Exception as e:
        # eine kaputte Datei darf nie dazu fuehren, dass geschaltet wird
        log.error('config.json nicht lesbar (%s) - Umschaltung bleibt aus', e)
        return clean_config({})


def num(v):
    try:
        if v is None or isinstance(v, (list, tuple)) and not v:
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def read_values(all_values):
    """Die fuenf Werte, die die Logik braucht, aus com.victronenergy.system."""
    g = lambda p: num(all_values.get(p))

    def total(paths):
        vals = [x for x in (g(p) for p in paths) if x is not None]
        return sum(vals) if vals else None

    ph = ('L1', 'L2', 'L3')
    return {
        'soc': g('/Dc/Battery/Soc'),
        'battery_w': g('/Dc/Battery/Power'),
        'pv_w': total(['/Dc/Pv/Power'] + ['/Ac/PvOnGrid/%s/Power' % p for p in ph]
                      + ['/Ac/PvOnOutput/%s/Power' % p for p in ph]),
        'load_w': total(['/Ac/Consumption/%s/Power' % p for p in ph]),
        'grid_w': total(['/Ac/Grid/%s/Power' % p for p in ph]),
    }


class Gx:
    """Zugriff auf das GX-Geraet ueber den D-Bus."""

    def __init__(self):
        import dbus
        self._dbus = dbus
        kind = dbus.bus.BusConnection.TYPE_SESSION if 'DBUS_SESSION_BUS_ADDRESS' in os.environ \
            else dbus.bus.BusConnection.TYPE_SYSTEM
        self.bus = dbus.bus.BusConnection(kind)

    def _get(self, service, path):
        return self.bus.call_blocking(service, path, 'com.victronenergy.BusItem', 'GetValue', '', (), timeout=3.0)

    def values(self):
        raw = self._get(SYSTEM, '/')
        return read_values({'/' + str(k).lstrip('/'): v for k, v in raw.items()})

    def relay_manual(self, n):
        return num(self._get(SETTINGS, FUNCTION_PATHS[n])) == MANUAL

    def relay_state(self, n):
        return num(self._get(SYSTEM, '/Relay/%d/State' % n))

    def set_relay(self, n, on):
        self.bus.call_blocking(SYSTEM, '/Relay/%d/State' % n, 'com.victronenergy.BusItem', 'SetValue', 'v',
                               (self._dbus.Int32(1 if on else 0, variant_level=1),), timeout=3.0)


class FakeGx:
    """Zum Ausprobieren ohne GX-Geraet: Werte aus einer JSON-Datei, Relais im Speicher."""

    def __init__(self, path):
        self.path, self.relays = path, {0: 0, 1: 0}

    def values(self):
        with open(self.path, encoding='utf-8') as f:
            return json.load(f)

    def relay_manual(self, n):
        return True

    def relay_state(self, n):
        return self.relays[n]

    def set_relay(self, n, on):
        self.relays[n] = 1 if on else 0


def write_status(data):
    tmp = STATUS + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATUS)


SERVICE_NAME = 'com.victronenergy.voelkumschaltung'
# Pfad im Menue -> (Schluessel in config.json, Art)
MENU = {
    '/Enabled': ('enabled', 'bool'), '/DryRun': ('dry_run', 'bool'), '/DirectEnabled': ('direct_enabled', 'bool'),
    '/OnSoc': ('on_soc', 'num'), '/OnSurplus': ('on_surplus_w', 'num'),
    '/DirectSoc': ('direct_soc', 'num'), '/DirectSurplus': ('direct_surplus_w', 'num'),
    '/OnDelay': ('on_delay_s', 'num'), '/OffSoc': ('off_soc', 'num'), '/OffGrid': ('off_grid_w', 'num'),
    '/DirectOffBattery': ('direct_off_battery_w', 'num'), '/OffDelay': ('off_delay_s', 'num'),
    '/MinOff': ('min_off_s', 'num'),
}
RELAY_CHOICES = {0: [0], 1: [1], 2: [0, 1]}   # Wert im Menue -> Relais


def menu_value(cfg, path):
    if path == '/Relay':
        return next(k for k, v in RELAY_CHOICES.items() if v == cfg['relays'])
    key, kind = MENU[path]
    return int(cfg[key]) if kind == 'bool' else int(round(cfg[key]))


def changed_config(cfg, path, value):
    """Neue Einstellungen nach einer Eingabe im Menue, oder None, wenn der Wert nicht geht."""
    raw = dict(cfg)
    try:
        if path == '/Relay':
            raw['relays'] = list(RELAY_CHOICES[int(value)])
            return clean_config(raw)
        key, kind = MENU[path]
        if kind == 'bool':
            if int(value) not in (0, 1):
                return None
            raw[key] = bool(int(value))
        else:
            raw[key] = float(value)
    except (KeyError, TypeError, ValueError):
        return None
    new = clean_config(raw)
    # clean_config ersetzt Unbrauchbares durch den Standard - dann wurde die Eingabe abgelehnt
    if kind == 'num' and abs(float(new[key]) - float(value)) > 0.5:
        return None
    return new


def save_config(cfg):
    tmp = CONFIG + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')
    os.replace(tmp, CONFIG)


class DummyBus(dict):
    """Ersatz fuer den D-Bus-Dienst, wenn ohne GX-Geraet probiert wird."""
    def add_path(self, path, value, **kw):
        self[path] = value


def status_text(s):
    if not s['enabled']:
        return 'Umschaltung ist ausgeschaltet.'
    head = 'Schütz angezogen: Strom aus der Anlage.' if s['on'] else 'Schütz abgefallen: eigener Netzanschluss.'
    if s['dry_run']:
        head = 'Probelauf (Relais wird nicht geschaltet). ' + head
    if s.get('problem'):
        head = 'STÖRUNG: %s. ' % s['problem'] + head
    soc = '–' if s['soc'] is None else '%d %%' % s['soc']
    sur = '–' if s['surplus_w'] is None else '%d W' % round(s['surplus_w'])
    return '%s Akku %s, Überschuss %s. %s' % (head, soc, sur, s['reason'])


class Service:
    def __init__(self, gx, bus=None):
        self.gx = gx
        self.bus = bus if bus is not None else DummyBus()
        self.cfg = load_config()
        self.cfg_mtime = self._mtime()
        self.switcher = Switcher(self.cfg)
        self.last_reason = None
        self.stop = False
        for path in list(MENU) + ['/Relay']:
            self.bus.add_path(path, menu_value(self.cfg, path), writeable=True, onchangecallback=self.on_menu)
        for path, value in (('/StatusText', ''), ('/State', 0), ('/Reason', ''), ('/Soc', None), ('/Surplus', None)):
            self.bus.add_path(path, value)

    def on_menu(self, path, value):
        """Eingabe im Menue des GX-Geraets: pruefen, speichern, sofort uebernehmen."""
        new = changed_config(self.cfg, path, value)
        if new is None:
            return False
        dropped = [n for n in self.cfg['relays'] if n not in new['relays']]
        if dropped and not self.cfg['dry_run']:
            for n in dropped:
                try:
                    self.gx.set_relay(n, False)
                except Exception:
                    pass
        self.cfg = self.switcher.cfg = new
        save_config(new)
        self.cfg_mtime = self._mtime()
        log.info('Menü: %s = %s', path, value)
        return True

    def publish(self, status):
        for path in list(MENU) + ['/Relay']:
            v = menu_value(self.cfg, path)
            if self.bus[path] != v:
                self.bus[path] = v
        self.bus['/StatusText'] = status_text(status)
        self.bus['/State'] = 1 if status['on'] else 0
        self.bus['/Reason'] = status['reason']
        self.bus['/Soc'] = status['soc']
        self.bus['/Surplus'] = status['surplus_w']

    def _mtime(self):
        try:
            return os.path.getmtime(CONFIG)
        except OSError:
            return None

    def apply(self, on):
        """Relais auf den gewuenschten Zustand bringen. Gibt eine Stoerung als Text zurueck."""
        problem = None
        for n in self.cfg['relays']:
            try:
                if not self.gx.relay_manual(n):
                    problem = 'Relais %d steht im GX-Gerät nicht auf „Manuell“' % (n + 1)
                    continue
                if self.cfg['dry_run']:
                    continue
                if self.gx.relay_state(n) != (1 if on else 0):
                    self.gx.set_relay(n, on)
                    log.info('Relais %d %s', n + 1, 'angezogen' if on else 'abgefallen')
            except Exception as e:
                problem = 'Relais %d nicht erreichbar: %s' % (n + 1, e)
        return problem

    def release(self):
        """Alles abfallen lassen - beim Beenden und bei Fehlern."""
        for n in (0, 1):
            if n not in self.cfg['relays'] or self.cfg['dry_run']:
                continue
            try:
                if self.gx.relay_manual(n) and self.gx.relay_state(n) != 0:
                    self.gx.set_relay(n, False)
                    log.info('Relais %d abgefallen (Dienst endet)', n + 1)
            except Exception as e:
                log.error('Relais %d liess sich nicht abschalten: %s', n + 1, e)

    def cycle(self, now):
        m = self._mtime()
        if m != self.cfg_mtime:
            old = self.cfg
            self.cfg, self.cfg_mtime = load_config(), m
            # Relais, die nicht mehr dazugehoeren, zuerst abfallen lassen
            dropped = [n for n in old['relays'] if n not in self.cfg['relays']]
            if dropped and not old['dry_run']:
                for n in dropped:
                    try:
                        self.gx.set_relay(n, False)
                    except Exception:
                        pass
            self.switcher.cfg = self.cfg
            log.info('Einstellungen neu geladen')
        try:
            values = self.gx.values()
        except Exception as e:
            values = None
            log.debug('Werte nicht lesbar: %s', e)
        on = self.switcher.step(now, values or {})
        problem = self.apply(on)
        if problem and on:
            # kann das Relais nicht sicher gesetzt werden, gilt es als abgefallen
            log.warning(problem)
        if self.switcher.reason != self.last_reason:
            self.last_reason = self.switcher.reason
            log.info(self.switcher.reason)
        v = values or {}
        status = {
            'version': VERSION,
            'time': time.strftime('%Y-%m-%d %H:%M:%S'),
            'enabled': self.cfg['enabled'],
            'dry_run': self.cfg['dry_run'],
            'on': bool(on),
            'mode': self.switcher.mode,
            'reason': self.switcher.reason,
            'problem': problem,
            'relays': [n + 1 for n in self.cfg['relays']],
            'soc': v.get('soc'),
            'surplus_w': surplus_w(v) if v else None,
            'pv_w': v.get('pv_w'), 'load_w': v.get('load_w'),
            'grid_w': v.get('grid_w'), 'battery_w': v.get('battery_w'),
        }
        write_status(status)
        self.publish(status)

    def run(self, cycles=None):
        log.info('dbus-voelk-umschaltung %s startet (Relais %s%s)', VERSION,
                 ', '.join(str(n + 1) for n in self.cfg['relays']), ', nur Probelauf' if self.cfg['dry_run'] else '')
        self.release()   # definierter Anfang: abgefallen
        done = 0
        try:
            while not self.stop and (cycles is None or done < cycles):
                try:
                    self.cycle(time.monotonic())
                except Exception as e:
                    log.error('Fehler im Durchlauf: %s - Relais fallen ab', e)
                    self.switcher._drop(time.monotonic(), 'Fehler: abgefallen')
                    self.release()
                done += 1
                if cycles is None:
                    time.sleep(INTERVAL)
        finally:
            self.release()
            log.info('beendet')


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    if '--simulate' in sys.argv:
        service = Service(FakeGx(sys.argv[sys.argv.index('--simulate') + 1]))
        signal.signal(signal.SIGTERM, lambda *_: setattr(service, 'stop', True))
        signal.signal(signal.SIGINT, lambda *_: setattr(service, 'stop', True))
        service.run()
        return

    import platform
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
    sys.path.insert(1, '/opt/victronenergy/dbus-systemcalc-py/ext/velib_python')
    from vedbus import VeDbusService
    DBusGMainLoop(set_as_default=True)
    gx = Gx()
    try:
        bus = VeDbusService(SERVICE_NAME, bus=gx.bus, register=False)
        late = True
    except TypeError:  # aeltere velib_python ohne register-Parameter
        bus = VeDbusService(SERVICE_NAME, bus=gx.bus)
        late = False
    bus.add_path('/Mgmt/ProcessName', __file__)
    bus.add_path('/Mgmt/ProcessVersion', '%s, Python %s' % (VERSION, platform.python_version()))
    bus.add_path('/Mgmt/Connection', 'GX-Relais')
    bus.add_path('/Version', VERSION)
    service = Service(gx, bus)
    if late:
        bus.register()
    log.info('dbus-voelk-umschaltung %s startet (Relais %s%s)', VERSION,
             ', '.join(str(n + 1) for n in service.cfg['relays']), ', nur Probelauf' if service.cfg['dry_run'] else '')
    service.release()   # definierter Anfang: abgefallen
    loop = GLib.MainLoop()

    def tick():
        try:
            service.cycle(time.monotonic())
        except Exception as e:
            log.error('Fehler im Durchlauf: %s - Relais fallen ab', e)
            service.switcher._drop(time.monotonic(), 'Fehler: abgefallen')
            service.release()
        return True

    GLib.timeout_add_seconds(INTERVAL, tick)
    for sig in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, lambda *_: loop.quit() or False)
    try:
        tick()
        loop.run()
    finally:
        service.release()
        log.info('beendet')


if __name__ == '__main__':
    main()
