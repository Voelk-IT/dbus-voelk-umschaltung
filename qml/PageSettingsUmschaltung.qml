// dbus-voelk-umschaltung: Menue fuer die klassische Oberflaeche (gui-v1) des GX-Geraets.
import QtQuick 1.1
import com.victron.velib 1.0
import "utils.js" as Utils

MbPage {
	id: root
	title: "Umschaltung"

	property string svc: "com.victronenergy.voelkumschaltung"
	property VBusItem statusItem: VBusItem { bind: Utils.path(svc, "/StatusText") }

	model: VisibleItemModel {
		MbItemText {
			text: statusItem.valid ? statusItem.value : "Der Dienst dbus-voelk-umschaltung läuft nicht."
			wrapMode: Text.WordWrap
			horizontalAlignment: Text.AlignHCenter
		}

		MbSwitch {
			name: "Umschaltung aktiv"
			bind: Utils.path(root.svc, "/Enabled")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
		}

		MbSwitch {
			name: "Nur Probelauf (Relais nicht schalten)"
			bind: Utils.path(root.svc, "/DryRun")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
		}

		MbItemOptions {
			description: "Relais für das Schütz"
			bind: Utils.path(root.svc, "/Relay")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "Relais 1"; value: 0 },
				MbOption { description: "Relais 2"; value: 1 },
				MbOption { description: "Relais 1 und 2"; value: 2 }
			]
		}

		MbItemText {
			text: "Einschalten: Strom aus der Anlage"
			show: statusItem.valid
		}

		MbSpinBox {
			description: "Akku mindestens (%)"
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			item {
				bind: Utils.path(root.svc, "/OnSoc")
				decimals: 0
				step: 1
				min: 10
				max: 100
			}
		}

		MbItemOptions {
			description: "und PV-Überschuss mindestens"
			bind: Utils.path(root.svc, "/OnSurplus")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "250 W"; value: 250 },
				MbOption { description: "500 W"; value: 500 },
				MbOption { description: "750 W"; value: 750 },
				MbOption { description: "1.000 W"; value: 1000 },
				MbOption { description: "1.500 W"; value: 1500 },
				MbOption { description: "2.000 W"; value: 2000 }
			]
		}

		MbSwitch {
			name: "Zusätzlich: Direkt-PV-Freigabe"
			bind: Utils.path(root.svc, "/DirectEnabled")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
		}

		MbSpinBox {
			description: "Direkt-PV: Akku mindestens (%)"
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			item {
				bind: Utils.path(root.svc, "/DirectSoc")
				decimals: 0
				step: 1
				min: 10
				max: 100
			}
		}

		MbItemOptions {
			description: "Direkt-PV: Überschuss mindestens"
			bind: Utils.path(root.svc, "/DirectSurplus")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "1.500 W"; value: 1500 },
				MbOption { description: "2.000 W"; value: 2000 },
				MbOption { description: "2.500 W"; value: 2500 },
				MbOption { description: "3.000 W"; value: 3000 },
				MbOption { description: "4.000 W"; value: 4000 },
				MbOption { description: "5.000 W"; value: 5000 }
			]
		}

		MbItemOptions {
			description: "Einschalten erst nach"
			bind: Utils.path(root.svc, "/OnDelay")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "30 Sekunden"; value: 30 },
				MbOption { description: "60 Sekunden"; value: 60 },
				MbOption { description: "90 Sekunden"; value: 90 },
				MbOption { description: "2 Minuten"; value: 120 },
				MbOption { description: "3 Minuten"; value: 180 },
				MbOption { description: "5 Minuten"; value: 300 }
			]
		}

		MbItemText {
			text: "Ausschalten: zurück auf den eigenen Netzanschluss"
			show: statusItem.valid
		}

		MbSpinBox {
			description: "Akku höchstens (%)"
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			item {
				bind: Utils.path(root.svc, "/OffSoc")
				decimals: 0
				step: 1
				min: 5
				max: 99
			}
		}

		MbItemOptions {
			description: "oder Netzbezug über"
			bind: Utils.path(root.svc, "/OffGrid")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "500 W"; value: 500 },
				MbOption { description: "1.000 W"; value: 1000 },
				MbOption { description: "1.500 W"; value: 1500 },
				MbOption { description: "2.000 W"; value: 2000 },
				MbOption { description: "3.000 W"; value: 3000 },
				MbOption { description: "5.000 W"; value: 5000 }
			]
		}

		MbItemOptions {
			description: "Direkt-PV: aus, wenn der Akku entladen wird mit"
			bind: Utils.path(root.svc, "/DirectOffBattery")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "250 W"; value: 250 },
				MbOption { description: "500 W"; value: 500 },
				MbOption { description: "1.000 W"; value: 1000 },
				MbOption { description: "2.000 W"; value: 2000 }
			]
		}

		MbItemOptions {
			description: "Ausschalten erst nach"
			bind: Utils.path(root.svc, "/OffDelay")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "15 Sekunden"; value: 15 },
				MbOption { description: "30 Sekunden"; value: 30 },
				MbOption { description: "45 Sekunden"; value: 45 },
				MbOption { description: "50 Sekunden"; value: 50 },
				MbOption { description: "60 Sekunden"; value: 60 },
				MbOption { description: "90 Sekunden"; value: 90 },
				MbOption { description: "2 Minuten"; value: 120 }
			]
		}

		MbItemOptions {
			description: "Mindestpause nach dem Ausschalten"
			bind: Utils.path(root.svc, "/MinOff")
			show: statusItem.valid
			writeAccessLevel: User.AccessUser
			possibleValues: [
				MbOption { description: "keine"; value: 0 },
				MbOption { description: "60 Sekunden"; value: 60 },
				MbOption { description: "2 Minuten"; value: 120 },
				MbOption { description: "5 Minuten"; value: 300 },
				MbOption { description: "10 Minuten"; value: 600 }
			]
		}
	}
}
