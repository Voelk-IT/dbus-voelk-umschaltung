#!/bin/bash
# Richtet dbus-voelk-umschaltung ein: Dienst, Menue im GX-Geraet (klassische und neue Oberflaeche)
# und Autostart nach Firmware-Updates (ueber /data/rc.local).
SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
DAEMON_NAME=${SCRIPT_DIR##*/}
QML_DIR=/opt/victronenergy/gui/qml

chmod 755 "$SCRIPT_DIR"/*.sh "$SCRIPT_DIR/service/run" "$SCRIPT_DIR/service/log/run"
mkdir -p /var/log/$DAEMON_NAME

# beim ersten Mal: ausgeschaltet und im Probelauf, damit nichts ungewollt schaltet
[ -f "$SCRIPT_DIR/config.json" ] || cp "$SCRIPT_DIR/config.example.json" "$SCRIPT_DIR/config.json"

# --- Dienst ---------------------------------------------------------------
ln -sfn "$SCRIPT_DIR/service" "/service/$DAEMON_NAME"

# --- Menue "Einstellungen -> Umschaltung" --------------------------------
install_menu() {
    if [ ! -f "$QML_DIR/PageSettings.qml" ]; then
        echo "Klassische Oberflaeche (gui-v1) nicht gefunden - Menue wird nicht eingebaut."
        return
    fi
    # Die klassische Oberflaeche gibt es mit Qt 4 ("import QtQuick 1.1") und, in neuerer
    # Firmware, mit Qt 6 ("import QtQuick"). Die Seiten bekommen deshalb genau die
    # import-Zeilen, die das Einstellungsmenue dieses Geraets selbst verwendet.
    local tmp=/tmp/$DAEMON_NAME-qml
    rm -rf "$tmp"; mkdir -p "$tmp"
    local header
    header=$(grep '^import ' "$QML_DIR/PageSettings.qml" | grep -v 'net.connman')
    echo "$header" | grep -q 'as Utils' || header="$header
import \"utils.js\" as Utils"
    for f in "$SCRIPT_DIR"/qml/*.qml; do
        { echo "$header"; grep -v '^import ' "$f"; } > "$tmp/$(basename "$f")"
    done

    local need=0
    for f in "$tmp"/*.qml; do
        cmp -s "$f" "$QML_DIR/$(basename "$f")" || need=1
    done
    grep -q "dbus-voelk-umschaltung BEGIN" "$QML_DIR/PageSettings.qml" || need=1
    if [ $need -eq 0 ]; then rm -rf "$tmp"; return; fi

    # Das Systemlaufwerk ist ab Werk schreibgeschuetzt.
    if [ -x /opt/victronenergy/swupdate-scripts/remount-rw.sh ]; then
        /opt/victronenergy/swupdate-scripts/remount-rw.sh
    fi
    if ! cp "$tmp"/*.qml "$QML_DIR/"; then
        echo "Menue-Dateien konnten nicht kopiert werden - Menue wird nicht eingebaut."
        return
    fi
    rm -rf "$tmp"
    [ -f "$QML_DIR/PageSettings.qml.voelkumschaltung-orig" ] || cp "$QML_DIR/PageSettings.qml" "$QML_DIR/PageSettings.qml.voelkumschaltung-orig"
    python3 "$SCRIPT_DIR/menu-patch.py" add "$QML_DIR/PageSettings.qml" || return
    RESTART_GUI=1
    echo "Klassische Oberflaeche: Einstellungen -> Umschaltung (ganz unten)"
}

# --- Neue Oberflaeche (gui-v2): Plugin unter Einstellungen -> Integrationen -> UI Plugins
# Der App-Ordner ist gx-app/, die Plugin-Dateien liegen in gx-app/gui-v2/.
# Es liegen zwei Fassungen bei, die Oberflaeche nimmt die zu ihrer Version passende:
#   Umschaltung.json             gui-v2 bis 1.4.0
#   VoelkUmschaltung.Umschaltung.json  gui-v2 ab 1.4.1 (Victron.GuiPlugins)
install_plugin() {
    [ -d /opt/victronenergy/gui-v2 ] || return
    mkdir -p /data/apps/available /data/apps/enabled
    if [ "$(readlink /data/apps/enabled/$DAEMON_NAME 2>/dev/null)" != "/data/apps/available/$DAEMON_NAME" ]; then
        ln -sfn "$SCRIPT_DIR/gx-app" "/data/apps/available/$DAEMON_NAME"
        ln -sfn "/data/apps/available/$DAEMON_NAME" "/data/apps/enabled/$DAEMON_NAME"
        RESTART_GUI=1
        echo "Neue Oberflaeche: Einstellungen -> Integrationen -> UI Plugins -> Umschaltung"
    fi
}

RESTART_GUI=0
install_menu
install_plugin
if [ $RESTART_GUI -eq 1 ]; then
    # Oberflaeche neu starten, damit die Menuepunkte erscheinen
    if [ -e /service/gui ]; then
        svc -t /service/gui
    elif [ -e /service/start-gui ]; then
        svc -t /service/start-gui
    fi
fi

# --- nach Firmware-Updates wieder einrichten -------------------------------
filename=/data/rc.local
if [ ! -f $filename ]; then
    echo "#!/bin/bash" > $filename
    echo >> $filename
    chmod 755 $filename
fi
grep -qxF "$SCRIPT_DIR/install.sh" $filename || echo "$SCRIPT_DIR/install.sh" >> $filename

echo "Installiert."
