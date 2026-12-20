import QtQuick
import Victron.GuiPlugins

PluginPage {
	id: root

	title: "Umschaltung"

	PluginDataItem { id: statusItem; serviceType: "voelkumschaltung"; path: "/StatusText" }

	PluginItemListView {
		PluginPrimaryListLabel {
			text: statusItem.valid ? statusItem.value : "Der Dienst dbus-voelk-umschaltung läuft nicht."
		}

		PluginListSwitch {
			text: "Umschaltung aktiv"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/Enabled"
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSwitch {
			text: "Nur Probelauf (Relais nicht schalten)"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/DryRun"
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Relais für das Schütz"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/Relay"
			optionModel: [ { display: "Relais 1", value: 0 }, { display: "Relais 2", value: 1 }, { display: "Relais 1 und 2", value: 2 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: "Einschalten: Strom aus der Anlage"
			preferredVisible: statusItem.valid
		}

		PluginListSpinBox {
			text: "Akku mindestens (%)"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OnSoc"
			from: 10
			to: 100
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "und PV-Überschuss mindestens"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OnSurplus"
			optionModel: [ { display: "250 W", value: 250 }, { display: "500 W", value: 500 }, { display: "750 W", value: 750 }, { display: "1.000 W", value: 1000 }, { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSwitch {
			text: "Zusätzlich: Direkt-PV-Freigabe"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/DirectEnabled"
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListSpinBox {
			text: "Direkt-PV: Akku mindestens (%)"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/DirectSoc"
			from: 10
			to: 100
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Direkt-PV: Überschuss mindestens"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/DirectSurplus"
			optionModel: [ { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 }, { display: "2.500 W", value: 2500 }, { display: "3.000 W", value: 3000 }, { display: "4.000 W", value: 4000 }, { display: "5.000 W", value: 5000 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Einschalten erst nach"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OnDelay"
			optionModel: [ { display: "30 Sekunden", value: 30 }, { display: "60 Sekunden", value: 60 }, { display: "90 Sekunden", value: 90 }, { display: "2 Minuten", value: 120 }, { display: "3 Minuten", value: 180 }, { display: "5 Minuten", value: 300 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginPrimaryListLabel {
			text: "Ausschalten: zurück auf den eigenen Netzanschluss"
			preferredVisible: statusItem.valid
		}

		PluginListSpinBox {
			text: "Akku höchstens (%)"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OffSoc"
			from: 5
			to: 99
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "oder Netzbezug über"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OffGrid"
			optionModel: [ { display: "500 W", value: 500 }, { display: "1.000 W", value: 1000 }, { display: "1.500 W", value: 1500 }, { display: "2.000 W", value: 2000 }, { display: "3.000 W", value: 3000 }, { display: "5.000 W", value: 5000 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Direkt-PV: aus, wenn der Akku entladen wird mit"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/DirectOffBattery"
			optionModel: [ { display: "250 W", value: 250 }, { display: "500 W", value: 500 }, { display: "1.000 W", value: 1000 }, { display: "2.000 W", value: 2000 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Ausschalten erst nach"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/OffDelay"
			optionModel: [ { display: "15 Sekunden", value: 15 }, { display: "30 Sekunden", value: 30 }, { display: "45 Sekunden", value: 45 }, { display: "50 Sekunden", value: 50 }, { display: "60 Sekunden", value: 60 }, { display: "90 Sekunden", value: 90 }, { display: "2 Minuten", value: 120 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

		PluginListRadioButtonGroup {
			text: "Mindestpause nach dem Ausschalten"
			dataItem.serviceType: "voelkumschaltung"
			dataItem.path: "/MinOff"
			optionModel: [ { display: "keine", value: 0 }, { display: "60 Sekunden", value: 60 }, { display: "2 Minuten", value: 120 }, { display: "5 Minuten", value: 300 }, { display: "10 Minuten", value: 600 } ]
			preferredVisible: statusItem.valid
			writeAccessLevel: PluginAccessLevel.User
		}

	}
}
