#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Packt die Seiten aus gui-v2-src/ in die Plugin-Dateien unter gx-app/gui-v2/
und baut dist/VoelkUmschaltung.gxa.

    python3 tools/pack-gui-v2.py <Version>     packen, z. B. 1.0
    python3 tools/pack-gui-v2.py --check       pruefen, ob die gepackten Dateien
                                               zu den Quelltexten passen

Die Plugin-Datei ist JSON mit einer eingebetteten Qt-Ressource ("qres",
Formatversion 3), wie sie Victrons gui-v2-plugin-compiler.py mit rcc erzeugt.
Dieses Skript schreibt dieselbe Ressource ohne Qt-Werkzeuge.
"""
import base64
import hashlib
import io
import json
import os
import struct
import sys
import time
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_ID = 'VoelkUmschaltung'
TITLE = 'Umschaltung'
MAIN = 'UmschaltungMain.qml'
# (Quelltexte, Name des Plugins = Praefix der Ressource, weitere Felder)
PLUGINS = (
    ('gui-v2-src/guiplugins', APP_ID + '.Umschaltung',
     {'plugintitle': TITLE, 'minRequiredVersion': 'v1.4.1', 'maxRequiredVersion': '',
      'requiredGuiPluginsVersion': '1.0'}),
    ('gui-v2-src/legacy', 'Umschaltung',
     {'minRequiredVersion': 'v1.2.13', 'maxRequiredVersion': 'v1.4.0'}),
)
GXA = 'dist/%s.gxa' % APP_ID
GXAPP = {
    'AppName': 'Umschaltung (Völk-Solar)',
    'AppId': APP_ID,
    'SchemaVersion': '1.0',
    'Description': 'Menü für dbus-voelk-umschaltung: Schütz über die GX-Relais nach Akkustand, PV-Überschuss und Netzbezug schalten',
    'Company': 'Völk-Solar',
    'Website': 'https://github.com/Voelk-IT/dbus-voelk-umschaltung',
    'Components': {'Gui': [PLUGINS[0][1]]},
}
# leere Uebersetzungsdatei (en_US), wie lrelease sie fuer ein Plugin ohne Texte schreibt
EMPTY_QM = bytes.fromhex('3cb86418caef9c95cd211cbf60a1bddda700000005656e5f555388000000020101')
COMPRESSED, DIRECTORY = 1, 2


def qt_hash(name):
    h = 0
    for ch in (ord(c) for c in name):
        h = ((h << 4) + ch) & 0xffffffff
        h ^= (h & 0xf0000000) >> 23
        h &= 0x0fffffff
    return h


def read_rcc(blob):
    """-> (prefix, [(name, flags, gespeicherte Daten, Zeitstempel)])"""
    if blob[:4] != b'qres':
        raise ValueError('keine Qt-Ressource')
    version, tree, data, names = struct.unpack('>IIII', blob[4:20])
    if version != 3:
        raise ValueError('Formatversion %d wird nicht unterstuetzt' % version)

    def name_at(off):
        n = struct.unpack('>H', blob[names + off:names + off + 2])[0]
        return blob[names + off + 6:names + off + 6 + 2 * n].decode('utf-16-be')

    def entry(i):
        return blob[tree + 22 * i:tree + 22 * i + 22]

    _, flags, count, first = struct.unpack('>IHII', entry(0)[:14])
    noff, flags, count, first = struct.unpack('>IHII', entry(first)[:14])
    prefix, files = name_at(noff), []
    for i in range(first, first + count):
        noff, flags, _country, _lang, doff = struct.unpack('>IHHHI', entry(i)[:14])
        mtime = struct.unpack('>Q', entry(i)[14:22])[0]
        size = struct.unpack('>I', blob[data + doff:data + doff + 4])[0]
        files.append((doff, name_at(noff), flags, blob[data + doff + 4:data + doff + 4 + size], mtime))
    return prefix, [f[1:] for f in sorted(files)]


def write_rcc(prefix, files):
    """files: [(name, flags, gespeicherte Daten, Zeitstempel)]"""
    data, names, offsets = b'', b'', {}

    def add_name(name):
        nonlocal names
        off = len(names)
        names += struct.pack('>HI', len(name), qt_hash(name)) + name.encode('utf-16-be')
        return off

    prefix_off = add_name(prefix)
    for name, flags, stored, mtime in files:
        offsets[name] = (add_name(name), len(data))
        data += struct.pack('>I', len(stored)) + stored
    tree = struct.pack('>IHIIQ', 0, DIRECTORY, 1, 1, 0)
    tree += struct.pack('>IHIIQ', prefix_off, DIRECTORY, len(files), 2, 0)
    # Qt sucht die Eintraege eines Ordners per Hash - sie muessen danach sortiert sein
    for name, flags, stored, mtime in sorted(files, key=lambda f: qt_hash(f[0])):
        noff, doff = offsets[name]
        tree += struct.pack('>IHHHIQ', noff, flags, 0, 1, doff, mtime)
    head = 24
    return (b'qres' + struct.pack('>IIIII', 3, head + len(data) + len(names), head, head + len(data), 1)
            + data + names + tree)


def unpack(flags, stored):
    return zlib.decompress(stored[4:]) if flags & COMPRESSED else stored


def pack_file(raw):
    packed = struct.pack('>I', len(raw)) + zlib.compress(raw, 9)
    # wie rcc: nur komprimieren, wenn es deutlich etwas bringt
    return (COMPRESSED, packed) if len(packed) < len(raw) * 0.3 else (0, raw)


def sources(src):
    out = {}
    for name in sorted(os.listdir(os.path.join(ROOT, src))):
        if name.endswith('.qml'):
            with open(os.path.join(ROOT, src, name), 'rb') as f:
                out[name] = f.read()
    return out


def target(name):
    return os.path.join(ROOT, 'gx-app', 'gui-v2', name + '.json')


def check():
    ok = True
    for src, name, _ in PLUGINS:
        try:
            with open(target(name), encoding='utf-8') as f:
                plugin = json.load(f)
            prefix, files = read_rcc(base64.b64decode(plugin['resource']))
            packed = {n: unpack(fl, st) for n, fl, st, _ in files if n.endswith('.qml')}
            same = prefix == name and packed == sources(src)
        except (OSError, ValueError, KeyError) as e:
            same = False
            print(e)
        ok = ok and same
        print('%-48s %s' % ('gx-app/gui-v2/%s.json' % name, 'passt zu den Quelltexten' if same else 'WEICHT AB'))
    return ok


def build(version):
    now = int(time.time() * 1000)
    os.makedirs(os.path.join(ROOT, 'gx-app', 'gui-v2'), exist_ok=True)
    for src, name, extra in PLUGINS:
        files = [(name + '_en.qm', 0, EMPTY_QM, now)]
        for fname, raw in sources(src).items():
            flags, stored = pack_file(raw)
            files.append((fname, flags, stored, now))
        blob = write_rcc(name, files)
        plugin = {'name': name}
        plugin.update({k: v for k, v in extra.items() if k == 'plugintitle'})
        plugin['version'] = version
        plugin.update({k: v for k, v in extra.items() if k != 'plugintitle'})
        plugin['translations'] = ['qrc:/%s/%s_en.qm' % (name, name)]
        plugin['integrations'] = [{'type': 1, 'url': 'qrc:/%s/%s' % (name, MAIN)}]
        plugin['resource'] = base64.b64encode(blob).decode()
        with open(target(name), 'w', encoding='utf-8') as f:
            json.dump(plugin, f, indent=4)
            f.write('\n')
        print('%-48s %d Dateien, %d Bytes' % ('gx-app/gui-v2/%s.json' % name, len(files), len(blob)))

    members = {}
    members['gxapp.json'] = (json.dumps(dict(GXAPP, Version=version), indent=4, ensure_ascii=False) + '\n').encode('utf-8')
    with open(os.path.join(ROOT, 'LICENSE'), 'rb') as f:
        members['LICENSE'] = f.read()
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(target(PLUGINS[0][1]), 'gui-v2/%s.json' % PLUGINS[0][1])
    members[APP_ID + '.zip'] = inner.getvalue()
    members['SHA256SUMS'] = ''.join(
        '%s  %s\n' % (hashlib.sha256(members[n]).hexdigest(), n) for n in ('gxapp.json', 'LICENSE', APP_ID + '.zip')
    ).encode()
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    with zipfile.ZipFile(os.path.join(ROOT, GXA), 'w', zipfile.ZIP_DEFLATED) as z:
        for n, content in members.items():
            z.writestr(n, content)
    print('%-48s Version %s' % (GXA, version))


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    build(sys.argv[1])
    sys.exit(0 if check() else 1)
