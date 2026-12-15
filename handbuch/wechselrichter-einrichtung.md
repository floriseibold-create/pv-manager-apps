# Wechselrichter und Huawei-Speicher einrichten / Inverter and Huawei battery setup

**Entwicklungsstand / Draft:** Gerätebezogene Hinweise für 49 im Handbuch dokumentierte Wechselrichterprofile sowie Huawei LUNA2000. Konkrete Hersteller-Menüpfade sind nur dort angegeben, wo eine Quelle vorliegt; andere Abschnitte sind allgemeine Einrichtungshilfen, keine hardwaregeprüften Klickanleitungen. / Device-specific navigation for 49 documented inverter profiles and Huawei LUNA2000. Only sourced vendor paths are stated. Other sections are general setup guidance, not hardware-tested instructions.

[Zur Profilübersicht / Device profiles](geraeteprofile.md)

## generic-setup

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

### Vorhandener Modbus Manager / Existing Modbus Manager
1. Öffne die für dein Modell dokumentierte lokale Geräteoberfläche und aktiviere ausschließlich die für die vorhandene Modbus-Manager-Vorlage erforderliche Schnittstelle.
2. Ermittle Host bzw. serielle Verbindung, Port und Geräteadresse aus der realen Anlage. Verwende nur eine bereits verfügbare, zum Modell passende Vorlage; keine Register oder Standardwerte raten.
3. Vermeide parallele Verbindungen, wenn das Gerät diese nicht unterstützt. Erst Messwerte prüfen, dann gegebenenfalls dokumentierte Steuerfunktionen.

1. Open the documented local device interface for your model and enable only the interface required by the existing Modbus Manager template.
2. Obtain the actual host or serial connection, port and device address. Use only an existing template that matches the model; do not guess registers or defaults.
3. Avoid parallel connections if the device does not support them. Check readings before any documented control functions.

### Vorhandene HA-Sensoren / Existing HA sensors
1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

## huawei_luna2000_battery

**Huawei LUNA2000** · Profil / profile `huawei_luna2000_battery` · Integrationsdomain / integration domain: huawei_solar

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Richte den zugehörigen SUN2000 über Huawei Solar ein. Verwende keine zweite Modbus-Verbindung für den Speicher.
2. Prüfe in Home Assistant, ob SoC und Batterieleistung verfügbar sind. Aktiviere erweiterte Berechtigungen in Huawei Solar nur bei gewünschter Steuerung; prüfe die tatsächlich verfügbaren Dienste.

1. Set up the associated SUN2000 using Huawei Solar. Do not create a second Modbus connection for the battery.
2. Check battery state of charge and power in Home Assistant. Enable elevated permissions in Huawei Solar only if control is needed; check the available services.

[Integrations-/Herstellerdokumentation](https://github.com/wlcrs/huawei_solar)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## abb_aurora

**ABB / Power-One Aurora** · Profil / profile `abb_aurora` · Integrationsdomain / integration domain: aurora_abb_powerone

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## alphaess

**AlphaESS** · Profil / profile `alphaess` · Integrationsdomain / integration domain: alphaess

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## anker_x1

**Anker SOLIX X1 · Wechselrichter (HA-Sensoren)** · Profil / profile `anker_x1` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## apsystems

**APsystems ECU** · Profil / profile `apsystems` · Integrationsdomain / integration domain: apsystems

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## autarco

**Autarco** · Profil / profile `autarco` · Integrationsdomain / integration domain: autarco

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## deye_sunsynk_sofar_kstar

**Deye / Sunsynk / Sofar / KSTAR** · Profil / profile `deye_sunsynk_sofar_kstar` · Integrationsdomain / integration domain: solarman

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## e3dc

**E3/DC** · Profil / profile `e3dc` · Integrationsdomain / integration domain: e3dc

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## ecoflow

**EcoFlow PowerStream / PowerOcean** · Profil / profile `ecoflow` · Integrationsdomain / integration domain: ecoflow

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## enphase_envoy

**Enphase Envoy** · Profil / profile `enphase_envoy` · Integrationsdomain / integration domain: enphase_envoy

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## envertech_evt800

**Envertech EVT800** · Profil / profile `envertech_evt800` · Integrationsdomain / integration domain: envertech_evt800

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fenecon_fems

**FENECON FEMS** · Profil / profile `fenecon_fems` · Integrationsdomain / integration domain: fems

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## foxess

**FoxESS Modbus** · Profil / profile `foxess` · Integrationsdomain / integration domain: foxess_modbus

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fronius

**Fronius** · Profil / profile `fronius` · Integrationsdomain / integration domain: fronius

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des Wechselrichters. Bei GEN24: Kommunikation → Solar API → Kommunikation über Solar API aktivieren.
2. Gib in der Fronius-Integration die lokale Adresse ein. Die Solar API liefert Messwerte; sie erlaubt keine aktive Regelung.

1. Open the inverter’s local web interface. On GEN24: Communication → Solar API → enable communication via Solar API.
2. Enter the local address in the Fronius integration. Solar API provides measurements; it does not provide active control.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/fronius/)
 · [Weitere Dokumentation](https://manuals.fronius.com/html/4204260312/en-US.html)

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fronius_verto

**Fronius Verto Plus** · Profil / profile `fronius_verto` · Integrationsdomain / integration domain: fronius

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des Verto. Unter Kommunikation → Solar API die Kommunikation über Solar API aktivieren, sofern dieser Integrationsweg genutzt wird.
2. Gib in der Fronius-Integration die lokale Adresse ein. Solar API liefert ausschließlich Messwerte.

1. Open the Verto local web interface. Under Communication → Solar API enable communication via Solar API when using this integration path.
2. Enter the local address in the Fronius integration. Solar API is read-only.

[Integrations-/Herstellerdokumentation](https://manuals.fronius.com/html/4204260531/en-US.html)
 · [Weitere Dokumentation](https://www.home-assistant.io/integrations/fronius/)

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## generic_ha_inverter

**Generisch – Home-Assistant-Leistungssensoren** · Profil / profile `generic_ha_inverter` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## givenergy

**GivEnergy Local** · Profil / profile `givenergy` · Integrationsdomain / integration domain: givenergy_local

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## goodwe

**GoodWe** · Profil / profile `goodwe` · Integrationsdomain / integration domain: goodwe

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe den lokalen Zugriff in SolarGo oder PvMaster. Ermittle die IP-Adresse des Wechselrichters bzw. Kommunikationsmoduls.
2. Falls die Verbindung scheitert: prüfe die Modbus-TCP-Option des Kommunikationsmoduls und die ARM-Firmware. Die HA-Integration unterstützt unter anderem Geräte mit UDP 8899.
3. Gib die lokale Adresse im GoodWe-Einrichtungsdialog ein. Verfügbare Sensoren hängen vom Modell ab; aus Messwerten folgt keine Schreibberechtigung.

1. Check local access in SolarGo or PvMaster and identify the inverter or communications module IP address.
2. If connection fails, check the dongle's Modbus TCP setting and ARM firmware. The HA integration supports devices listening on UDP 8899, among others.
3. Enter the local address in the GoodWe setup dialog. Available sensors vary by model; readings do not imply write access.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/goodwe/)

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## goodwe_esa

**GoodWe ESA · Wechselrichter (HA-Sensoren)** · Profil / profile `goodwe_esa` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## growatt

**Growatt** · Profil / profile `growatt` · Integrationsdomain / integration domain: growatt_server

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## hoymiles_hiflow

**Hoymiles HiFlow HMS-WB (Bluetooth)** · Profil / profile `hoymiles_hiflow` · Integrationsdomain / integration domain: hiflow_ble

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## huawei_solar

**Huawei Solar** · Profil / profile `huawei_solar` · Integrationsdomain / integration domain: huawei_solar

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne FusionSolar → Geräte-Inbetriebnahme und melde dich mit deinem autorisierten Installateurkonto an.
2. Aktiviere die für dein Modell dokumentierte Modbus-TCP-Schnittstelle (bei RTU stattdessen den dokumentierten seriellen Anschluss). Beschränke den Zugriff, soweit möglich, auf Home Assistant im lokalen Netz.
3. Wähle im Huawei-Solar-Einrichtungsdialog die tatsächliche Verbindungsart; gib Host, Port und Geräteadresse entsprechend der eigenen Anlage ein. Aktiviere erweiterte Berechtigungen nur, wenn die Batteriesteuerung benötigt wird.

1. Open FusionSolar → Device commissioning and sign in with your authorised installer account.
2. Enable the Modbus TCP interface documented for your model (or use the documented serial connection for RTU). Where possible restrict access to Home Assistant on your local network.
3. In Huawei Solar select the actual connection type and enter the installation's host, port and device address. Enable elevated permissions only if battery control is required.

[Integrations-/Herstellerdokumentation](https://github.com/wlcrs/huawei_solar)
 · [Weitere Dokumentation](https://github.com/wlcrs/huawei_solar/wiki/connecting-to-the-inverter)

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## hypontech

**Hypontech** · Profil / profile `hypontech` · Integrationsdomain / integration domain: hypontech

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## imeon

**IMEON** · Profil / profile `imeon` · Integrationsdomain / integration domain: imeon_inverter

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## indevolt

**Indevolt** · Profil / profile `indevolt` · Integrationsdomain / integration domain: indevolt

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## kostal_plenticore

**Kostal Plenticore** · Profil / profile `kostal_plenticore` · Integrationsdomain / integration domain: kostal_plenticore

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## luxpower

**LuxPower** · Profil / profile `luxpower` · Integrationsdomain / integration domain: luxpower

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## midea_hec2

**Midea Hiconics HEC2 · Wechselrichter (HA-Sensoren)** · Profil / profile `midea_hec2` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## opendtu

**OpenDTU** · Profil / profile `opendtu` · Integrationsdomain / integration domain: opendtu

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## pvoutput

**PVOutput** · Profil / profile `pvoutput` · Integrationsdomain / integration domain: pvoutput

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## rct_power

**RCT Power** · Profil / profile `rct_power` · Integrationsdomain / integration domain: rct_power

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## saj

**SAJ** · Profil / profile `saj` · Integrationsdomain / integration domain: saj

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## senec

**SENEC.Home V2/V3** · Profil / profile `senec` · Integrationsdomain / integration domain: senec

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sigenergy

**Sigenergy** · Profil / profile `sigenergy` · Integrationsdomain / integration domain: sigenergy

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sma

**SMA** · Profil / profile `sma` · Integrationsdomain / integration domain: sma

**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des SMA-Geräts und prüfe, ob dein Modell von der ausgewählten Integration unterstützt wird.
2. Bei der normalen SMA-Solar-Integration die lokale Adresse und das autorisierte Benutzerkonto verwenden. EnnexOS-Geräte sind dort nicht allgemein unterstützt.

1. Open the local web interface and verify that the selected integration supports the SMA model.
2. For the standard SMA Solar integration use the local address and an authorised account. EnnexOS devices are not generally supported by this integration.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/sma/)

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge

**SolarEdge Cloud** · Profil / profile `solaredge` · Integrationsdomain / integration domain: solaredge

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_local

**SolarEdge Local** · Profil / profile `solaredge_local` · Integrationsdomain / integration domain: solaredge_local

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_modbus_multi

**SolarEdge Modbus Multi** · Profil / profile `solaredge_modbus_multi` · Integrationsdomain / integration domain: solaredge_modbus_multi

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_nexis

**SolarEdge Nexis · Wechselrichter (HA-Sensoren)** · Profil / profile `solaredge_nexis` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solarlog

**Solar-Log** · Profil / profile `solarlog` · Integrationsdomain / integration domain: solarlog

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solarman

**Solarman (generisch)** · Profil / profile `solarman` · Integrationsdomain / integration domain: solarman

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solax

**SolaX** · Profil / profile `solax` · Integrationsdomain / integration domain: solax

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solax_modbus

**SolaX Modbus** · Profil / profile `solax_modbus` · Integrationsdomain / integration domain: solax_modbus

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solis

**Solis** · Profil / profile `solis` · Integrationsdomain / integration domain: solis

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sonnen

**sonnenBatterie** · Profil / profile `sonnen` · Integrationsdomain / integration domain: sonnenbatterie

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sungrow_sg_cx

**Sungrow SG-CX / CX-P2 · Stringwechselrichter** · Profil / profile `sungrow_sg_cx` · Integrationsdomain / integration domain: —

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Dieses Profil nutzt vorhandene Home-Assistant-Sensoren. Richte die passende externe Integration nach deren Dokumentation ein; das Profil selbst ist kein Gerätetreiber.
2. Öffne anschließend Einstellungen → Geräte & Dienste und kontrolliere die Entitäten. Im PV Manager „HA-Geräte neu einlesen“ wählen bzw. die Entitäten zuordnen.

1. This profile uses existing Home Assistant sensors. Set up the appropriate external integration according to its documentation; the profile is not a device driver.
2. Then open Settings → Devices & services and check the entities. In PV Manager re-read the HA devices or assign the entities.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sungrow_sh

**Sungrow SH Wechselrichter** · Profil / profile `sungrow_sh` · Integrationsdomain / integration domain: sungrow

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## tesla_powerwall

**Tesla Powerwall** · Profil / profile `tesla_powerwall` · Integrationsdomain / integration domain: powerwall

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## victron_gx

**Victron GX** · Profil / profile `victron_gx` · Integrationsdomain / integration domain: modbus

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## zeversolar

**Zeversolar** · Profil / profile `zeversolar` · Integrationsdomain / integration domain: zeversolar

**Allgemeine Einrichtungshilfe – exakter Hersteller-Menüpfad noch offen / General setup guidance – exact vendor menu path pending**

1. Prüfe Modell, Firmware und bereits vorhandene Home-Assistant-Geräte. Verwende eine funktionierende Anbindung weiter.
2. Wenn das Gerät noch nicht angebunden ist, wähle im Setup Assistant „Installieren & einrichten“ und folge dem Dialog der ausgewählten Integration. Trage nur die dort benötigten, an der Anlage überprüften Angaben ein.
3. Kontrolliere danach in Home Assistant die Aktualität der PV-Leistung und gegebenenfalls Netzleistung, Speicherleistung und SoC. Steuerung erst nach bestätigter Unterstützung und sicherer Funktionsprüfung freigeben.

1. Check model, firmware and existing Home Assistant devices. Reuse a working connection.
2. If the device is not connected yet, choose Install & configure in the Setup Assistant and follow the selected integration's dialog. Enter only the requested values verified for your installation.
3. In Home Assistant check that PV power and, where applicable, grid power, battery power and state of charge are current. Enable control only after confirming support and safe operation.

Wenn der Assistent eine vorhandene Modbus-Manager-Vorlage auswählt, gilt stattdessen der [Modbus-Manager-Ablauf](#vorhandener-modbus-manager--existing-modbus-manager). / If the assistant selects an existing Modbus Manager template, follow that workflow instead.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

