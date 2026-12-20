#!/bin/bash
# Stoppt den Dienst (das Relais faellt dabei ab), entfernt Menue und Autostart. Der Ordner selbst bleibt liegen.
SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
DAEMON_NAME=${SCRIPT_DIR##*/}
QML_DIR=/opt/victronenergy/gui/qml

svc -d "/service/$DAEMON_NAME" "/service/$DAEMON_NAME/log" 2>/dev/null
rm -f "/service/$DAEMON_NAME"
pkill -f "supervise $DAEMON_NAME" 2>/dev/null
pkill -f "$SCRIPT_DIR/dbus-voelk-umschaltung.py" 2>/dev/null
[ -f /data/rc.local ] && sed -i "\|$SCRIPT_DIR/install.sh|d" /data/rc.local

RESTART_GUI=0
if [ -L "/data/apps/enabled/$DAEMON_NAME" ] || [ -L "/data/apps/available/$DAEMON_NAME" ]; then
    rm -f "/data/apps/enabled/$DAEMON_NAME" "/data/apps/available/$DAEMON_NAME"
    RESTART_GUI=1
fi

if [ -f "$QML_DIR/PageSettings.qml" ] && grep -q "dbus-voelk-umschaltung BEGIN" "$QML_DIR/PageSettings.qml"; then
    [ -x /opt/victronenergy/swupdate-scripts/remount-rw.sh ] && /opt/victronenergy/swupdate-scripts/remount-rw.sh
    python3 "$SCRIPT_DIR/menu-patch.py" remove "$QML_DIR/PageSettings.qml"
    rm -f "$QML_DIR/PageSettingsUmschaltung.qml" "$QML_DIR/PageSettings.qml.voelkumschaltung-orig"
    RESTART_GUI=1
fi
if [ $RESTART_GUI -eq 1 ]; then
    if [ -e /service/gui ]; then svc -t /service/gui; elif [ -e /service/start-gui ]; then svc -t /service/start-gui; fi
fi
echo "Deinstalliert."
