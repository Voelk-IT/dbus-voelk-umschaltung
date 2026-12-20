import QtQuick
import Victron.VenusOS

Page {
	id: root

	readonly property string svc: BackendConnection.serviceUidForType("voelkumschaltung")
	VeQuickItem { id: statusItem; uid: root.svc + "/StatusText" }

	title: "Umschaltung"

	GradientListView {
		model: VisibleItemModel {
			PrimaryListLabel {
				text: statusItem.valid ? statusItem.value : "Der Dienst dbus-voelk-umschaltung läuft nicht."
			}

			ListSwitch {
				text: "Umschaltung aktiv"
				dataItem.uid: root.svc + "/Enabled"
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSwitch {
				text: "Nur Probelauf (Relais nicht schalten)"
				dataItem.uid: root.svc + "/DryRun"
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Relais für das Schütz"
				dataItem.uid: root.svc + "/Relay"
				optionModel: [ { display: "Relais 1", value: 0 }, { display: "Relais 2", value: 1 }, { display: "Relais 1 und 2", value: 2 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: "Einschalten: Strom aus der Anlage"
				preferredVisible: statusItem.valid
			}

			ListSpinBox {
				text: "Akku mindestens (%)"
				dataItem.uid: root.svc + "/OnSoc"
				from: 10
				to: 100
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "und PV-Überschuss mindestens"
				dataItem.uid: root.svc + "/OnSurplus"
				optionModel: [ { display: "250 W", value: 250 }, { display: "500 W", value: 500 }, { display: "750 W", value: 750 }, { display: "1.000 W", value: 1000 }, { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSwitch {
				text: "Zusätzlich: Direkt-PV-Freigabe"
				dataItem.uid: root.svc + "/DirectEnabled"
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListSpinBox {
				text: "Direkt-PV: Akku mindestens (%)"
				dataItem.uid: root.svc + "/DirectSoc"
				from: 10
				to: 100
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Direkt-PV: Überschuss mindestens"
				dataItem.uid: root.svc + "/DirectSurplus"
				optionModel: [ { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 }, { display: "2.500 W", value: 2500 }, { display: "3.000 W", value: 3000 }, { display: "4.000 W", value: 4000 }, { display: "5.000 W", value: 5000 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Einschalten erst nach"
				dataItem.uid: root.svc + "/OnDelay"
				optionModel: [ { display: "30 Sekunden", value: 30 }, { display: "60 Sekunden", value: 60 }, { display: "90 Sekunden", value: 90 }, { display: "2 Minuten", value: 120 }, { display: "3 Minuten", value: 180 }, { display: "5 Minuten", value: 300 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			PrimaryListLabel {
				text: "Ausschalten: zurück auf den eigenen Netzanschluss"
				preferredVisible: statusItem.valid
			}

			ListSpinBox {
				text: "Akku höchstens (%)"
				dataItem.uid: root.svc + "/OffSoc"
				from: 5
				to: 99
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "oder Netzbezug über"
				dataItem.uid: root.svc + "/OffGrid"
				optionModel: [ { display: "500 W", value: 500 }, { display: "1.000 W", value: 1000 }, { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 }, { display: "3.000 W", value: 3000 }, { display: "5.000 W", value: 5000 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Direkt-PV: aus, wenn der Akku entladen wird mit"
				dataItem.uid: root.svc + "/DirectOffBattery"
				optionModel: [ { display: "250 W", value: 250 }, { display: "500 W", value: 500 }, { display: "1.000 W", value: 1000 }, { display: "2.000 W", value: 2000 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Ausschalten erst nach"
				dataItem.uid: root.svc + "/OffDelay"
				optionModel: [ { display: "15 Sekunden", value: 15 }, { display: "30 Sekunden", value: 30 }, { display: "45 Sekunden", value: 45 }, { display: "50 Sekunden", value: 50 }, { display: "60 Sekunden", value: 60 }, { display: "90 Sekunden", value: 90 }, { display: "2 Minuten", value: 120 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

			ListRadioButtonGroup {
				text: "Mindestpause nach dem Ausschalten"
				dataItem.uid: root.svc + "/MinOff"
				optionModel: [ { display: "keine", value: 0 }, { display: "60 Sekunden", value: 60 }, { display: "2 Minuten", value: 120 }, { display: "5 Minuten", value: 300 }, { display: "10 Minuten", value: 600 } ]
				preferredVisible: statusItem.valid
				writeAccessLevel: VenusOS.User_AccessType_User
			}

		}
	}
}
