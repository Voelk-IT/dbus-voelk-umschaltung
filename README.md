# dbus-voelk-umschaltung

Plugin für Victron-GX-Geräte (Cerbo GX, Venus OS): hält über die Relais des GX-Geräts ein
Schütz angezogen, solange ein Mieter oder Nachbar Strom aus der eigenen Anlage bekommen darf.
Fällt das Relais ab, hängt er wieder an seinem eigenen Netzanschluss.

Die Abrechnung der gelieferten Kilowattstunden macht dieses Plugin nicht. Dafür gibt es
[dbus-voelk-mieterstrom](https://github.com/Voelk-IT/dbus-voelk-mieterstrom); beide laufen
nebeneinander auf demselben GX-Gerät.

## Wann geschaltet wird

| | Bedingung | Standard |
|---|---|---|
| **Ein** (Speicher-Freigabe) | Akku mindestens 83 % **und** PV-Überschuss über 750 W | nach 90 s |
| **Ein** (Direkt-PV, abschaltbar) | Akku mindestens 50 % **und** PV-Überschuss über 2.500 W | nach 90 s |
| **Aus** | Akku höchstens 78 % | nach 50 s |
| **Aus** (Notbremse) | Netzbezug am Hauptzähler über 1.500 W | nach 50 s |
| **Aus** (nur Direkt-PV) | der Akku wird mit mehr als 500 W entladen, oder Akku unter 47 % | nach 50 s |
| **Aus** (sofort) | Dienst beendet, Fehler, oder 60 s lang kein Akkustand | sofort |

- PV-Überschuss = PV-Leistung minus Verbrauch des Hauses, beides aus dem GX-Gerät.
- Wurde über Direkt-PV eingeschaltet, gilt die 78-%-Grenze erst, wenn der Akku einmal 83 % erreicht hat.
  Sonst würde das Schütz bei 60 % Akku sofort wieder abfallen.
- Nach dem Abfallen bleibt es mindestens 2 Minuten aus.
- Die Bedingung muss die ganze Verzögerung lang ohne Unterbrechung gelten. Wolken und kurze
  Lastspitzen schalten deshalb nicht.

## Voraussetzungen

- Das Relais steht im GX-Gerät auf **Manuell** (Einstellungen → Relais → Funktion). Steht es auf
  etwas anderem, fasst das Plugin es nicht an und meldet eine Störung.
- Das Schütz ist so verdrahtet, dass der Mieter **bei abgefallenem Relais am eigenen Netz** hängt.
- Die Verriegelung zwischen Netz und Anlage ist mechanisch/elektrisch im Schaltschrank gelöst.
  Dieses Plugin ersetzt sie nicht.
- Für die Notbremse braucht das GX-Gerät einen Netzzähler. Ohne ihn entfällt diese Bedingung.

## Installation

Als root per SSH auf dem GX-Gerät:

```
cd /data
wget -O umschaltung.tgz https://github.com/Voelk-IT/dbus-voelk-umschaltung/archive/refs/heads/main.tar.gz
mkdir -p dbus-voelk-umschaltung && tar xzf umschaltung.tgz --strip-components=1 -C dbus-voelk-umschaltung
./dbus-voelk-umschaltung/install.sh
```

Nach der Installation ist die Umschaltung **ausgeschaltet** und im **Probelauf**: Es wird
mitgerechnet und angezeigt, aber kein Relais geschaltet.

## Einstellen am Display

- Neue Oberfläche: Einstellungen → Integrationen → UI Plugins → Umschaltung
- Klassische Oberfläche: Einstellungen → Umschaltung (ganz unten)

Dort stehen der aktuelle Zustand und alle Werte. Jede Änderung gilt sofort und wird gespeichert.
Reihenfolge bei der Inbetriebnahme:

1. „Umschaltung aktiv" einschalten, „Nur Probelauf" eingeschaltet lassen.
2. Einen sonnigen Tag lang beobachten, ob die Statuszeile zu den richtigen Zeiten „angezogen" meldet.
3. „Nur Probelauf" ausschalten. Erst jetzt schaltet das Relais.

Feinere Werte als im Menü (zum Beispiel 800 W) lassen sich in `config.json` eintragen; die Datei
wird ohne Neustart übernommen. Auf der Kommandozeile zeigt `./status.sh` den Zustand.

## Ausprobieren ohne GX-Gerät

```
python3 tests/test_logic.py
python3 tests/test_service.py
echo '{"soc": 90, "pv_w": 4000, "load_w": 800, "grid_w": 20, "battery_w": 1500}' > /tmp/werte.json
python3 dbus-voelk-umschaltung.py --simulate /tmp/werte.json
```

## Entfernen

`/data/dbus-voelk-umschaltung/uninstall.sh` – der Dienst endet, das Relais fällt ab, Menü und Autostart
werden entfernt.

## Stand

Version 1.0.0. Die Schaltlogik ist mit Tests abgedeckt. An einer echten Anlage mit Schütz ist das
Plugin noch nicht gelaufen.
