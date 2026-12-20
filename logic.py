"""Schaltlogik fuer die Umschaltung eines Nachbarn/Mieters auf die eigene Anlage.

Reine Rechenlogik ohne D-Bus, damit sie sich vollstaendig testen laesst.
Das Relais haelt das Schuetz: angezogen = der Mieter bekommt Strom aus der Anlage,
abgefallen = er haengt an seinem eigenen Netzanschluss. Im Zweifel faellt es ab.
"""

DEFAULTS = {
    'enabled': False,            # erst nach dem Einrichten einschalten
    'dry_run': False,            # nur mitschreiben, Relais nicht anfassen
    'relays': [0],               # 0 = Relais 1, 1 = Relais 2 des GX-Geraets
    # EIN ueber den Speicher: Akku voll genug und etwas PV-Ueberschuss
    'on_soc': 83.0,
    'on_surplus_w': 750.0,
    # EIN direkt aus der PV (tagsueber): Akku halb voll und viel Ueberschuss
    'direct_enabled': True,
    'direct_soc': 50.0,
    'direct_surplus_w': 2500.0,
    'on_delay_s': 90,
    # AUS
    'off_soc': 78.0,             # gilt, wenn ueber den Speicher eingeschaltet wurde
    'off_grid_w': 1500.0,        # Notbremse: Netzbezug des Hauptzaehlers
    'direct_off_battery_w': 500.0,  # Direkt-PV: aus, wenn der Akku so stark entladen wird
    'off_delay_s': 50,
    'min_off_s': 120,            # Mindestpause nach dem Abfallen
    'stale_s': 60,               # ohne frische Werte so lange: sofort abfallen
}

LIMITS = {
    'on_soc': (10, 100), 'off_soc': (5, 99), 'direct_soc': (10, 100),
    'on_surplus_w': (0, 50000), 'direct_surplus_w': (0, 50000), 'off_grid_w': (100, 50000),
    'direct_off_battery_w': (0, 50000),
    'on_delay_s': (10, 3600), 'off_delay_s': (5, 3600), 'min_off_s': (0, 86400), 'stale_s': (15, 600),
}


def clean_config(raw):
    """Einstellungen pruefen; alles Unbrauchbare faellt auf den Standard zurueck."""
    cfg = dict(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    for key in ('enabled', 'dry_run', 'direct_enabled'):
        if isinstance(raw.get(key), bool):
            cfg[key] = raw[key]
    for key, (lo, hi) in LIMITS.items():
        v = raw.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            cfg[key] = float(v) if key.endswith(('_soc', '_w')) else int(v)
    relays = raw.get('relays')
    if isinstance(relays, list) and relays and all(r in (0, 1) for r in relays):
        cfg['relays'] = sorted(set(relays))
    # Ein- und Ausschaltschwelle brauchen Abstand, sonst flattert das Schuetz
    if cfg['off_soc'] > cfg['on_soc'] - 2:
        cfg['off_soc'] = cfg['on_soc'] - 2
    return cfg


def surplus_w(values):
    """PV-Ueberschuss: was die PV gerade mehr liefert, als das Haus verbraucht."""
    pv, load = values.get('pv_w'), values.get('load_w')
    if pv is None or load is None:
        return None
    return pv - load


class Switcher:
    """Entscheidet bei jedem Aufruf von step(), ob das Schuetz angezogen sein soll."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.on = False
        self.mode = None          # 'speicher' oder 'direkt', solange eingeschaltet
        self.reason = 'Start: abgefallen'
        self._want_since = None   # seit wann die Ein- bzw. Aus-Bedingung ohne Unterbrechung gilt
        self._want = None
        self._off_at = None
        self._fresh_at = None

    def _drop(self, now, reason):
        if self.on:
            self._off_at = now
        self.on, self.mode, self.reason = False, None, reason
        self._want = self._want_since = None

    def step(self, now, values):
        """now: Sekunden (monoton). values: soc, pv_w, load_w, grid_w, battery_w (None = fehlt)."""
        c = self.cfg
        if not c['enabled']:
            self._drop(now, 'ausgeschaltet')
            return self.on
        if self.reason == 'ausgeschaltet':
            self.reason = 'abgefallen: wartet auf Akkustand und PV-Überschuss'
        soc = values.get('soc') if values else None
        if soc is not None:
            self._fresh_at = now
        if soc is None:
            # ohne Akkustand wird nicht geschaltet; faellt er zu lange aus, faellt das Schuetz ab
            if self._fresh_at is None or now - self._fresh_at > c['stale_s']:
                self._drop(now, 'keine Werte von der Anlage')
            return self.on
        surplus = surplus_w(values)
        grid = values.get('grid_w')
        batt = values.get('battery_w')

        if self.on:
            if self.mode == 'direkt' and soc >= c['on_soc']:
                self.mode = 'speicher'   # der Akku ist inzwischen voll genug
            why = None
            if grid is not None and grid > c['off_grid_w']:
                why = 'Netzbezug %d W' % grid
            elif self.mode == 'speicher' and soc <= c['off_soc']:
                why = 'Akku %d %%' % soc
            elif self.mode == 'direkt' and soc < c['direct_soc'] - 3:
                why = 'Akku %d %%' % soc
            elif self.mode == 'direkt' and batt is not None and batt < -c['direct_off_battery_w']:
                why = 'PV reicht nicht mehr, Akku wird entladen'
            if why is None:
                self._want = self._want_since = None
                return self.on
            if self._want != 'off':
                self._want, self._want_since = 'off', now
            if now - self._want_since >= c['off_delay_s']:
                self._drop(now, 'abgefallen: ' + why)
            return self.on

        # abgefallen: darf wieder angezogen werden?
        mode = None
        if grid is not None and grid > c['off_grid_w']:
            mode = None
        elif surplus is not None and soc >= c['on_soc'] and surplus > c['on_surplus_w']:
            mode = 'speicher'
        elif c['direct_enabled'] and surplus is not None and soc >= c['direct_soc'] and surplus > c['direct_surplus_w']:
            mode = 'direkt'
        if mode is None or (self._off_at is not None and now - self._off_at < c['min_off_s']):
            self._want = self._want_since = None
            return self.on
        if self._want != 'on':
            self._want, self._want_since = 'on', now
        if now - self._want_since >= c['on_delay_s']:
            self.on, self.mode = True, mode
            self.reason = 'angezogen: %s, Akku %d %%, Überschuss %d W' % (
                'Speicher-Freigabe' if mode == 'speicher' else 'Direkt-PV', soc, surplus)
            self._want = self._want_since = None
        return self.on
