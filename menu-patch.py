#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Traegt den Menuepunkt "Umschaltung" in das Einstellungsmenue der
klassischen Oberflaeche (gui-v1) ein oder entfernt ihn wieder.

    menu-patch.py add    <PageSettings.qml>
    menu-patch.py remove <PageSettings.qml>

Der Eintrag oeffnet die eigentliche Seite erst beim Antippen ueber ihren
Dateinamen. Das Einstellungsmenue selbst haengt damit nicht von den Dateien
dieses Treibers ab.
"""
import re
import sys

BEGIN = '//// dbus-voelk-umschaltung BEGIN'
END = '//// dbus-voelk-umschaltung END'
BLOCK = '''\t\t%s
\t\tMbOK {
\t\t\tdescription: "Umschaltung"
\t\t\tvalue: "Öffnen"
\t\t\twriteAccessLevel: User.AccessUser
\t\t\tonClicked: pageStack.push("/opt/victronenergy/gui/qml/PageSettingsUmschaltung.qml")
\t\t}
\t\t%s
''' % (BEGIN, END)


def remove(text):
    return re.sub(r'[ \t]*%s.*?%s[ \t]*\n' % (re.escape(BEGIN), re.escape(END)), '', text, flags=re.S)


def add(text):
    text = remove(text)
    last = text.rstrip().rfind('}')           # Ende von MbPage
    inner = text.rfind('}', 0, last)          # Ende von model: VisibleItemModel
    if last < 0 or inner < 0:
        raise SystemExit('PageSettings.qml hat einen unerwarteten Aufbau - nichts geaendert')
    line_start = text.rfind('\n', 0, inner) + 1
    return text[:line_start] + BLOCK + text[line_start:]


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('add', 'remove'):
        raise SystemExit(__doc__)
    path = sys.argv[2]
    with open(path, encoding='utf-8') as f:
        old = f.read()
    new = add(old) if sys.argv[1] == 'add' else remove(old)
    if new != old:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(new)
        print('geaendert')


if __name__ == '__main__':
    main()
