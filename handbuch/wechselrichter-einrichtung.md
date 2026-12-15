# Wechselrichter und Huawei-Speicher einrichten / Inverter and Huawei battery setup

**Entwicklungsstand / Draft:** 49 Wechselrichterprofile und Huawei LUNA2000 mit zweisprachigen, gerätespezifischen Einrichtungshinweisen. Quellenstand: 15.12.2026. Die Profile sind nicht hardwaregeprüft. Bei fehlender Modell- oder Firmwarebestätigung sind Hinweise ausdrücklich begrenzt; es werden keine unbekannten Menüpfade, Register oder Schreibberechtigungen vorausgesetzt. / 49 inverter profiles and Huawei LUNA2000 with bilingual device-specific setup guidance. Sources reviewed 15 Dec 2026. No hardware validation. Unconfirmed model or firmware details are explicitly limited; no unknown menu paths, registers or write permissions are assumed.

[Zur Profilübersicht / Device profiles](geraeteprofile.md)

## Schnellnavigation / Quick navigation

Wähle das Profil anhand der tatsächlichen Geräteanbindung, nicht nur anhand der Marke. / Choose the profile based on the actual device connection, not just the brand.

[Huawei LUNA2000 Speicher / battery](#huawei_luna2000_battery)

| Wechselrichter / Inverter | HA-Domain | Pflichtrollen / Required roles |
| --- | --- | --- |
| [ABB / Power-One Aurora](#abb_aurora) | aurora_abb_powerone | `pv_power`, `real_load_power` |
| [AlphaESS](#alphaess) | alphaess | `pv_power`, `real_load_power` |
| [Anker SOLIX X1 · Wechselrichter (HA-Sensoren)](#anker_x1) | — | `pv_power` |
| [APsystems ECU](#apsystems) | apsystems | `pv_power`, `real_load_power` |
| [Autarco](#autarco) | autarco | `pv_power`, `real_load_power` |
| [Deye / Sunsynk / Sofar / KSTAR](#deye_sunsynk_sofar_kstar) | solarman | `pv_power`, `real_load_power` |
| [E3/DC](#e3dc) | e3dc | `pv_power`, `real_load_power` |
| [EcoFlow PowerStream / PowerOcean](#ecoflow) | ecoflow | `pv_power`, `real_load_power` |
| [Enphase Envoy](#enphase_envoy) | enphase_envoy | `pv_power`, `real_load_power` |
| [Envertech EVT800](#envertech_evt800) | envertech_evt800 | `pv_power`, `real_load_power` |
| [FENECON FEMS](#fenecon_fems) | fems | `pv_power`, `real_load_power` |
| [FoxESS Modbus](#foxess) | foxess_modbus | `pv_power`, `real_load_power` |
| [Fronius](#fronius) | fronius | `pv_power`, `real_load_power` |
| [Fronius Verto Plus](#fronius_verto) | fronius | `pv_power` |
| [Generisch – Home-Assistant-Leistungssensoren](#generic_ha_inverter) | — | `pv_power`, `real_load_power` |
| [GivEnergy Local](#givenergy) | givenergy_local | `pv_power`, `real_load_power` |
| [GoodWe](#goodwe) | goodwe | `pv_power`, `real_load_power` |
| [GoodWe ESA · Wechselrichter (HA-Sensoren)](#goodwe_esa) | — | `pv_power` |
| [Growatt](#growatt) | growatt_server | `pv_power`, `real_load_power` |
| [Hoymiles HiFlow HMS-WB (Bluetooth)](#hoymiles_hiflow) | hiflow_ble | `pv_power` |
| [Huawei Solar](#huawei_solar) | huawei_solar | `pv_power`, `real_load_power` |
| [Hypontech](#hypontech) | hypontech | `pv_power`, `real_load_power` |
| [IMEON](#imeon) | imeon_inverter | `pv_power`, `real_load_power` |
| [Indevolt](#indevolt) | indevolt | `pv_power`, `real_load_power` |
| [Kostal Plenticore](#kostal_plenticore) | kostal_plenticore | `pv_power`, `real_load_power` |
| [LuxPower](#luxpower) | luxpower | `pv_power`, `real_load_power` |
| [Midea Hiconics HEC2 · Wechselrichter (HA-Sensoren)](#midea_hec2) | — | `pv_power` |
| [OpenDTU](#opendtu) | opendtu | `pv_power`, `real_load_power` |
| [PVOutput](#pvoutput) | pvoutput | `pv_power`, `real_load_power` |
| [RCT Power](#rct_power) | rct_power | `pv_power`, `real_load_power` |
| [SAJ](#saj) | saj | `pv_power`, `real_load_power` |
| [SENEC.Home V2/V3](#senec) | senec | `pv_power`, `real_load_power` |
| [Sigenergy](#sigenergy) | sigenergy | `pv_power`, `real_load_power` |
| [SMA](#sma) | sma | `pv_power`, `real_load_power` |
| [SolarEdge Cloud](#solaredge) | solaredge | `pv_power`, `real_load_power` |
| [SolarEdge Local](#solaredge_local) | solaredge_local | `pv_power`, `real_load_power` |
| [SolarEdge Modbus Multi](#solaredge_modbus_multi) | solaredge_modbus_multi | `pv_power`, `real_load_power` |
| [SolarEdge Nexis · Wechselrichter (HA-Sensoren)](#solaredge_nexis) | — | `pv_power` |
| [Solar-Log](#solarlog) | solarlog | `pv_power`, `real_load_power` |
| [Solarman (generisch)](#solarman) | solarman | `pv_power`, `real_load_power` |
| [SolaX](#solax) | solax | `pv_power`, `real_load_power` |
| [SolaX Modbus](#solax_modbus) | solax_modbus | `pv_power`, `real_load_power` |
| [Solis](#solis) | solis | `pv_power`, `real_load_power` |
| [sonnenBatterie](#sonnen) | sonnenbatterie | `pv_power`, `real_load_power` |
| [Sungrow SG-CX / CX-P2 · Stringwechselrichter](#sungrow_sg_cx) | — | `pv_power` |
| [Sungrow SH Wechselrichter](#sungrow_sh) | sungrow | `pv_power`, `real_load_power` |
| [Tesla Powerwall](#tesla_powerwall) | powerwall | `pv_power`, `real_load_power` |
| [Victron GX](#victron_gx) | modbus | `pv_power`, `real_load_power` |
| [Zeversolar](#zeversolar) | zeversolar | `pv_power`, `real_load_power` |

## Prüfen vor Freigabe / Checks before enabling control

| Prüfung / Check | Erwartung / Expected result |
| --- | --- |
| Geräteidentität / Device identity | Modell, Firmware und HA-Gerät stimmen überein / Model, firmware and HA device match |
| Aktualität / Freshness | Leistung reagiert auf reale Änderungen; unavailable bleibt unbekannt / Power responds to real changes; unavailable stays unknown |
| Einheiten / Units | W und kW bzw. Wh und kWh nicht verwechseln / Do not confuse W and kW or Wh and kWh |
| Netz / Grid | Bezug und Einspeisung anhand eines realen Lastwechsels prüfen / Verify import and export with a real load change |
| Mehrere WR / Multiple inverters | Einzel-PV-Leistungen summieren, Standort-Gesamtwerte nur einmal erfassen / Sum individual PV outputs, count site totals only once |
| Steuerung / Control | Erst dokumentierte Schreibfähigkeit, Grenzen und Rücklesung bestätigen; konkurrierende Regler vermeiden / Confirm documented write support, limits and readback first; avoid competing controllers |

Bei nicht erfüllter Prüfung Automatik nicht freigeben. Siehe [Inbetriebnahme](inbetriebnahme.md) und [Fehlerhilfe](fehlerhilfe.md). / Do not enable automation if a check fails. See [commissioning](inbetriebnahme.md) and [troubleshooting](fehlerhilfe.md).

Die Pflichtrollen stammen aus dem ausgelieferten [Profilkatalog](geraeteprofile.md), nicht aus einer Hardwareabnahme. / Required roles come from the shipped profile catalog, not hardware acceptance testing.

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

**PV-Manager-Pflichtrollen / Required profile roles:** `battery_soc`.

SoC-Semantik und verfügbare Lade-/Entladeleistung separat bestätigen. / Confirm SoC semantics and available charge/discharge power separately.

**Huawei LUNA2000** · Profil / profile `huawei_luna2000_battery` · Integrationsdomain / integration domain: huawei_solar


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Richte den zugehörigen SUN2000 über Huawei Solar ein. Verwende keine zweite Modbus-Verbindung für den Speicher.
2. Prüfe in Home Assistant, ob SoC und Batterieleistung verfügbar sind. Aktiviere erweiterte Berechtigungen in Huawei Solar nur bei gewünschter Steuerung; prüfe die tatsächlich verfügbaren Dienste.

1. Set up the associated SUN2000 using Huawei Solar. Do not create a second Modbus connection for the battery.
2. Check battery state of charge and power in Home Assistant. Enable elevated permissions in Huawei Solar only if control is needed; check the available services.

[Integrations-/Herstellerdokumentation](https://github.com/wlcrs/huawei_solar)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## abb_aurora

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**ABB / Power-One Aurora** · Profil / profile `abb_aurora` · Integrationsdomain / integration domain: aurora_abb_powerone


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Lass den dokumentierten RS485-Anschluss des Aurora-Wechselrichters mit einem geeigneten USB-RS485-Adapter verbinden. Die HA-Integration unterstützt hier keinen TCP/IP-Zugang.
2. Bei Tageslicht in HA Einstellungen → Geräte & Dienste → Integration hinzufügen → Aurora ABB PowerOne Solar PV. Seriellen Anschluss und tatsächliche Geräteadresse wählen (häufig 2).
3. PV-Leistung prüfen; nachts kann das Gerät nicht erreichbar sein.

1. Have the documented Aurora RS485 connection attached via a suitable USB-RS485 adapter. This HA integration does not support TCP/IP access.
2. During daylight go to HA Settings → Devices & services → Add integration → Aurora ABB PowerOne Solar PV. Select the serial port and actual device address (often 2).
3. Check PV power; the inverter may be unavailable at night.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/aurora_abb_powerone/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## alphaess

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**AlphaESS** · Profil / profile `alphaess` · Integrationsdomain / integration domain: alphaess


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Melde dich im AlphaESS Open API Portal an und registriere deine eigene Anlage für den Entwicklerzugang.
2. Übernimm AppID und AppSecret ausschließlich in den Einrichtungsdialog der passenden AlphaESS-Integration. Nicht im PV Manager oder im Handbuch speichern.
3. Prüfe Anlagenzuordnung und Aktualität der Cloud-Messwerte; daraus folgt keine lokale Schreibberechtigung.

1. Sign in to the AlphaESS Open API portal and register your own system for developer access.
2. Enter the AppID and AppSecret only in the matching AlphaESS integration's setup dialog, not in PV Manager or the manual.
3. Check the site assignment and freshness of cloud readings; these do not imply local write access.

[Integrations-/Herstellerdokumentation](https://github.com/CharlesGillanders/homeassistant-alphaESS)

[Weitere Dokumentation](https://open.alphaess.com/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## anker_x1

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**Anker SOLIX X1 · Wechselrichter (HA-Sensoren)** · Profil / profile `anker_x1` · Integrationsdomain / integration domain: —


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Das Profil erwartet vorhandene HA-Sensoren; die Unterstützung des X1 in der gewählten Anker-Integration muss separat bestätigt werden.
2. Prüfe in Anker-App die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. This profile expects existing HA sensors; X1 support in the selected Anker integration must be confirmed separately.
2. Check operation in Anker-App. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

[Integrations-/Herstellerdokumentation](https://anker-webview-eu.anker.com/home-assistant)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## apsystems

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**APsystems ECU** · Profil / profile `apsystems` · Integrationsdomain / integration domain: apsystems


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Dieses Profil nennt ECU; die HA-Core-Integration APsystems ist für EZ1 dokumentiert. Prüfe zuerst das genaue Modell; verwende für ein ECU dessen passende vorhandene Integration.
2. Nur für EZ1: per Bluetooth in der APsystems-App verbinden → Settings → Local Mode → Enable Local Mode → Continuously. Bei fehlendem Menü die Dokumentation beachten; keine bestehende Cloud-Verbindung ungeprüft entfernen.
3. In HA APsystems hinzufügen; Leistung prüfen. Bei älteren EZ1 die dokumentierte Begrenzung der Schreibfrequenz beachten.

1. This profile names ECU; the HA core APsystems integration documents EZ1. Check the exact model first; use an appropriate existing integration for an ECU.
2. EZ1 only: connect via Bluetooth in the APsystems app → Settings → Local Mode → Enable Local Mode → Continuously. If the menu is missing, follow the documentation; do not remove a working cloud connection without checking.
3. Add APsystems in HA and verify power. Observe documented write-frequency limits for older EZ1 units.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/apsystems/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## autarco

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Autarco** · Profil / profile `autarco` · Integrationsdomain / integration domain: autarco


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe zuerst, ob die Anlage im eigenen Autarco-Konto angezeigt wird.
2. In HA die Autarco-Integration hinzufügen und dem Cloud-Anmeldedialog folgen. Keine lokale Modbus-Freigabe für diesen Cloud-Pfad nötig.
3. Die richtige Anlage und Zeitstempel der Leistung prüfen.

1. Check that your system is visible in your Autarco account.
2. Add Autarco in HA and follow its cloud setup dialog. No local Modbus enablement is required for this cloud path.
3. Verify the correct site and power timestamps.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/autarco/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## deye_sunsynk_sofar_kstar

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Deye / Sunsynk / Sofar / KSTAR** · Profil / profile `deye_sunsynk_sofar_kstar` · Integrationsdomain / integration domain: solarman


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Deye, Sunsynk, Sofar und KSTAR sind unterschiedliche Gerätefamilien. Prüfe das exakte Modell und den Solarman-kompatiblen Logger.
2. Prüfe am Datenlogger, ob es sich um eine von deiner Solarman-Integration unterstützte Variante handelt. Der Logger und nicht zwingend der Wechselrichter ist der Netzwerk-Endpunkt.
3. IP-Adresse und Logger-Seriennummer aus Router und Geräteetikett ermitteln. In der passenden Solarman-Integration das exakte Geräteprofil wählen; der Port ist implementationsabhängig (klassischer Logger häufig 8899).
4. PV-, Netz- und Speicherwerte mit der Originalanzeige vergleichen. Keine fremden Registerprofile oder Schreibfunktionen ausprobieren.

1. Deye, Sunsynk, Sofar and KSTAR are different device families. Check the exact model and compatible Solarman logger.
2. Check whether your data logger variant is supported by the installed Solarman integration. The logger, not necessarily the inverter, is the network endpoint.
3. Obtain IP and logger serial from the router and label. Select the exact device profile in the matching Solarman integration; port varies by implementation (classic logger often 8899).
4. Compare PV, grid and battery data with the original display. Do not try unrelated register profiles or write functions.

[Integrations-/Herstellerdokumentation](https://github.com/StephanJoubert/home_assistant_solarman)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## e3dc

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**E3/DC** · Profil / profile `e3dc` · Integrationsdomain / integration domain: e3dc


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob dein Hauskraftwerk das in der gewählten HA-Integration dokumentierte Protokoll unterstützt. Die HA-Core-Integration E3/DC unterstützt keine ausschließlich über RSCP erreichbaren Anlagen.
2. Für die Core-Integration den dokumentierten E3/DC-Modbus-Protokollmodus am eigenen Gerät prüfen und im HA-Dialog die lokale Adresse eintragen. Bestehende RSCP-Anbindungen nicht umstellen, sondern weiterverwenden.
3. Für RSCP die Dokumentation der tatsächlich installierten Integration verwenden; Sensoren und Steuerung getrennt prüfen.

1. Check that your system supports the protocol documented for the selected HA integration. The HA core E3/DC integration does not support RSCP-only systems.
2. For the core integration, verify the documented E3/DC Modbus protocol mode on the device and enter its local address in HA. Keep any working RSCP connection instead of switching protocols.
3. For RSCP use the installed integration's documentation; verify readings and control separately.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/e3dc/)

[Weitere Dokumentation](https://github.com/volkerrichert/home-assistant-e3dc)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## ecoflow

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**EcoFlow PowerStream / PowerOcean** · Profil / profile `ecoflow` · Integrationsdomain / integration domain: ecoflow


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. PowerStream und PowerOcean verwenden unterschiedliche Integrationswege. Prüfe das Modell und die tatsächlich installierte EcoFlow-Integration.
2. Für Cloud-Anbindung die benötigten API-Daten ausschließlich im passenden HA-Dialog eingeben; für eine dokumentierte lokale PowerOcean-Anbindung die vorhandene Integration und deren Gerätefreigabe verwenden.
3. Die verlinkte Integration ist eine mögliche Alternative, keine automatische Änderung des Profil-Backends. Messwerte und Schreibfähigkeit getrennt prüfen.

1. PowerStream and PowerOcean use different integration paths. Check the model and actually installed EcoFlow integration.
2. For cloud access enter required API credentials only in the matching HA dialog; for documented local PowerOcean access use the existing integration and its device enablement.
3. The linked integration is a possible alternative, not an automatic change to this profile's backend. Verify readings and write capability separately.

[Integrations-/Herstellerdokumentation](https://github.com/shuette42/ecoflow-energy-ha)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## enphase_envoy

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Enphase Envoy** · Profil / profile `enphase_envoy` · Integrationsdomain / integration domain: enphase_envoy


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob das IQ Gateway/Envoy im lokalen Netz erreichbar ist. IP-Adresse aus der Router-Geräteliste ermitteln.
2. In HA Einstellungen → Geräte & Dienste → Enphase Envoy hinzufügen. Je nach Firmware die angeforderten Enlighten-Zugangsdaten oder ein gültiges Token im HA-Dialog eingeben.
3. Bei manueller Token-Eingabe Ablaufdatum beachten; unter Integration → Neu konfigurieren aktualisieren. PV-Leistung am richtigen Gateway prüfen.

1. Check that the IQ Gateway/Envoy is reachable on your local network; obtain its address from the router.
2. Add Enphase Envoy under HA Settings → Devices & services. Depending on firmware, enter the requested Enlighten credentials or valid token in the HA dialog.
3. For manual tokens, track expiry and renew via the integration's Reconfigure action. Check PV power on the correct gateway.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/enphase_envoy/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## envertech_evt800

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Envertech EVT800** · Profil / profile `envertech_evt800` · Integrationsdomain / integration domain: envertech_evt800


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Bei Tageslicht den EVT800 per WLAN ins lokale Netz bringen; seine IP-Adresse im Router ablesen.
2. Lokale Geräte-Weboberfläche öffnen, autorisiert anmelden → Other settings → Protocol → TCP server.
3. In HA Envertech EVT800 hinzufügen, IP, tatsächlichen TCP-Port (dokumentierter Standard 14889) und TCP server auswählen. Leistung prüfen.

1. During daylight connect the EVT800 to local Wi-Fi and find its IP address in the router.
2. Open its local web UI, sign in as authorised → Other settings → Protocol → TCP server.
3. Add Envertech EVT800 in HA, enter IP and actual TCP port (documented default 14889), select TCP server, and check power.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/envertech_evt800/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fenecon_fems

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**FENECON FEMS** · Profil / profile `fenecon_fems` · Integrationsdomain / integration domain: fems


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Im FEMS-Online-Monitoring die vorhandenen FEMS-Apps prüfen; für die REST/JSON-Anbindung muss die passende lesende Schnittstelle verfügbar sein.
2. Lokale FEMS-Adresse ermitteln und gemäß der installierten FEMS-Integration konfigurieren. Nutzt diese Modbus statt REST, gilt die dazugehörige FEMS-App-Dokumentation.
3. Schreibzugriff ist eine separate Funktion; nur bei vorhandener Freigabe und dokumentierter Unterstützung konfigurieren.

1. Check installed FEMS apps in FEMS online monitoring; REST/JSON access requires the appropriate read interface.
2. Identify the local FEMS address and configure the installed FEMS integration. If it uses Modbus instead of REST, use the corresponding FEMS app documentation.
3. Write access is separate; configure it only if enabled and documented.

[Integrations-/Herstellerdokumentation](https://docs.fenecon.de/fems/fems-app/interfaces/App_REST-JSON_read_access.html)

[Weitere Dokumentation](https://docs.fenecon.de/fems/fems-app/App_ModbusTCP_read_access.html)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## foxess

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**FoxESS Modbus** · Profil / profile `foxess` · Integrationsdomain / integration domain: foxess_modbus


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe die genaue FoxESS-Baureihe und den vom Integrationsprojekt unterstützten Anschluss (RS485-Adapter oder dokumentierter Netzwerkadapter). Ein beliebiger WLAN-Dongle ist kein garantierter Modbus-Zugang.
2. In HA die vorhandene FoxESS-Modbus-Integration öffnen bzw. nach ihrer Anleitung installieren. Verbindungstyp, Adresse und Modell passend zum tatsächlich genutzten Adapter auswählen.
3. Messwerte prüfen; Schreibzugriff nur bei nachgewiesener Modellunterstützung freigeben.

1. Check the exact FoxESS series and the integration's supported connection (RS485 adapter or documented network adapter). An arbitrary Wi-Fi dongle is not necessarily a Modbus endpoint.
2. Open the existing FoxESS Modbus integration or install it according to its instructions. Select connection type, address and model matching the actual adapter.
3. Verify readings; enable writes only for confirmed supported hardware.

[Integrations-/Herstellerdokumentation](https://github.com/nathanmarlor/foxess_modbus)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fronius

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Fronius** · Profil / profile `fronius` · Integrationsdomain / integration domain: fronius


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des Wechselrichters. Bei GEN24: Kommunikation → Solar API → Kommunikation über Solar API aktivieren.
2. Gib in der Fronius-Integration die lokale Adresse ein. Die Solar API liefert Messwerte; sie erlaubt keine aktive Regelung.

1. Open the inverter’s local web interface. On GEN24: Communication → Solar API → enable communication via Solar API.
2. Enter the local address in the Fronius integration. Solar API provides measurements; it does not provide active control.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/fronius/)

### Modbus Manager (vorhandene Vorlage / existing template)

1. Für GEN24 im lokalen Webinterface die Modbus-Schnittstelle nach dem modellgerechten Fronius-Handbuch aktivieren; Solar API ist ein anderer Zugriffsweg.
2. Im Modbus Manager die vorhandene Fronius-GEN24-Vorlage wählen und Host, Port sowie Geräteadresse aus der Anlage übernehmen. Andere Fronius-Modelle nicht pauschal mit GEN24 gleichsetzen.
3. Für aktive Batteriesteuerung die dokumentierte Modbus-Schreibfreigabe prüfen. Steuerung erst nach sicherer Prüfung aktivieren.

1. For GEN24 enable the Modbus interface in the local UI according to the model-specific Fronius manual; Solar API is a different access path.
2. In Modbus Manager select the existing Fronius GEN24 template and enter the actual host, port and unit address. Do not assume other Fronius models match GEN24.
3. For active battery control verify the documented Modbus write permission. Enable control only after safe verification.

[Modbus Manager – vorhandene Gerätevorlagen](https://github.com/TCzerny/ha-modbus-manager)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## fronius_verto

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**Fronius Verto Plus** · Profil / profile `fronius_verto` · Integrationsdomain / integration domain: fronius


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des Verto. Unter Kommunikation → Solar API die Kommunikation über Solar API aktivieren, sofern dieser Integrationsweg genutzt wird.
2. Gib in der Fronius-Integration die lokale Adresse ein. Solar API liefert ausschließlich Messwerte.

1. Open the Verto local web interface. Under Communication → Solar API enable communication via Solar API when using this integration path.
2. Enter the local address in the Fronius integration. Solar API is read-only.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/fronius/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## generic_ha_inverter

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Generisch – Home-Assistant-Leistungssensoren** · Profil / profile `generic_ha_inverter` · Integrationsdomain / integration domain: —


**Manuelle Sensorzuordnung / Manual sensor mapping**

1. Es gibt keinen festgelegten Gerätetreiber für dieses Profil. Eine externe HA-Integration oder ein verifizierter Leistungssensor ist erforderlich.
2. Prüfe in Home Assistant die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. No fixed device driver exists for this profile. An external HA integration or verified power sensor is required.
2. Check operation in Home Assistant. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## givenergy

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**GivEnergy Local** · Profil / profile `givenergy` · Integrationsdomain / integration domain: givenergy_local


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Wechselrichter im lokalen Netzwerk erreichbar machen und IP/Hostname aus dem Router ablesen.
2. In HA GivEnergy Local hinzufügen; laut Projektdokumentation ist TCP 8899 erreichbar zu halten. Tatsächlichen Port prüfen.
3. Messwerte und verfügbare Ladefunktionen prüfen, ohne parallel eine konkurrierende Steuerung zu betreiben.

1. Make the inverter reachable on the local network and obtain its IP/hostname from the router.
2. Add GivEnergy Local in HA; the project documents TCP 8899. Verify the actual port.
3. Check readings and available charging functions without running a competing controller.

[Integrations-/Herstellerdokumentation](https://github.com/cdpuk/givenergy-local)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## goodwe

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**GoodWe** · Profil / profile `goodwe` · Integrationsdomain / integration domain: goodwe


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe den lokalen Zugriff in SolarGo oder PvMaster. Ermittle die IP-Adresse des Wechselrichters bzw. Kommunikationsmoduls.
2. Falls die Verbindung scheitert: prüfe die Modbus-TCP-Option des Kommunikationsmoduls und die ARM-Firmware. Die HA-Integration unterstützt unter anderem Geräte mit UDP 8899.
3. Gib die lokale Adresse im GoodWe-Einrichtungsdialog ein. Verfügbare Sensoren hängen vom Modell ab; aus Messwerten folgt keine Schreibberechtigung.

1. Check local access in SolarGo or PvMaster and identify the inverter or communications module IP address.
2. If connection fails, check the dongle's Modbus TCP setting and ARM firmware. The HA integration supports devices listening on UDP 8899, among others.
3. Enter the local address in the GoodWe setup dialog. Available sensors vary by model; readings do not imply write access.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/goodwe/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## goodwe_esa

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**GoodWe ESA · Wechselrichter (HA-Sensoren)** · Profil / profile `goodwe_esa` · Integrationsdomain / integration domain: —


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Die GoodWe-Core-Integration ist kein Beleg für ESA-Kompatibilität. Die konkrete ESA-Schnittstelle vor der Zuordnung prüfen.
2. Prüfe in SolarGo die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. Core GoodWe support does not establish ESA compatibility. Verify the actual ESA interface before mapping.
2. Check operation in SolarGo. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/goodwe/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## growatt

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Growatt** · Profil / profile `growatt` · Integrationsdomain / integration domain: growatt_server


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Für Growatt Server zuerst im eigenen ShinePhone/ShineServer-Konto prüfen, ob die Anlage online ist.
2. Growatt in HA hinzufügen und den jeweils angebotenen Anmeldeweg verwenden. Nur die zum eigenen Konto passende Region wählen.
3. Wird stattdessen der Modbus Manager ausgewählt, muss das exakte MIN/MOD/MAX-Modell samt Kommunikationsadapter zur vorhandenen Vorlage passen. Cloud-Zugang ist keine lokale Modbus-Freigabe.

1. For Growatt Server, first check that the system is online in your ShinePhone/ShineServer account.
2. Add Growatt in HA and use the offered authentication method and correct account region.
3. If Modbus Manager is selected instead, the exact MIN/MOD/MAX model and communications adapter must match an existing template. Cloud access does not enable local Modbus.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/growatt_server/)

### Modbus Manager (vorhandene Vorlage / existing template)

1. Für MIN/MOD/MAX den Modelltyp und den tatsächlich unterstützten lokalen Kommunikationsadapter anhand der Modbus-Manager-Dokumentation prüfen. ShineServer-Zugang allein ist keine Modbus-Verbindung.
2. Passende vorhandene Vorlage wählen und tatsächlichen Host, Port und Unit-ID eintragen. Bei fehlender Modbus-Freigabe Herstellerdokumentation bzw. Installateur nutzen.

1. For MIN/MOD/MAX verify the exact model and supported local adapter against the Modbus Manager documentation. ShineServer access alone is not Modbus access.
2. Select the existing matching template and enter actual host, port and unit ID. Use model documentation or the installer if Modbus is not available.

[Modbus Manager – vorhandene Gerätevorlagen](https://github.com/TCzerny/ha-modbus-manager)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## hoymiles_hiflow

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**Hoymiles HiFlow HMS-WB (Bluetooth)** · Profil / profile `hoymiles_hiflow` · Integrationsdomain / integration domain: hiflow_ble


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe die HMS-*-WB/HiFlow-Modellkompatibilität und ob HA Bluetooth-Empfang am Wechselrichter hat; gegebenenfalls einen unterstützten Bluetooth-Proxy verwenden.
2. HiFlow BLE nach Projektdokumentation hinzufügen und das tatsächlich gefundene Gerät auswählen. Keine OpenDTU- oder Modbus-IP für diesen Bluetooth-Pfad eingeben.
3. Live-Leistung bei Tageslicht prüfen.

1. Check HMS-*-WB/HiFlow model compatibility and HA Bluetooth coverage; use a supported Bluetooth proxy if required.
2. Add HiFlow BLE as documented and select the discovered device. Do not enter an OpenDTU or Modbus IP for this Bluetooth path.
3. Verify live power in daylight.

[Integrations-/Herstellerdokumentation](https://github.com/TheTiEr/ha-hiflow-ble)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## huawei_solar

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Huawei Solar** · Profil / profile `huawei_solar` · Integrationsdomain / integration domain: huawei_solar


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne FusionSolar → Geräte-Inbetriebnahme und melde dich mit deinem autorisierten Installateurkonto an.
2. Aktiviere die für dein Modell dokumentierte Modbus-TCP-Schnittstelle (bei RTU stattdessen den dokumentierten seriellen Anschluss). Beschränke den Zugriff, soweit möglich, auf Home Assistant im lokalen Netz.
3. Wähle im Huawei-Solar-Einrichtungsdialog die tatsächliche Verbindungsart; gib Host, Port und Geräteadresse entsprechend der eigenen Anlage ein. Aktiviere erweiterte Berechtigungen nur, wenn die Batteriesteuerung benötigt wird.

1. Open FusionSolar → Device commissioning and sign in with your authorised installer account.
2. Enable the Modbus TCP interface documented for your model (or use the documented serial connection for RTU). Where possible restrict access to Home Assistant on your local network.
3. In Huawei Solar select the actual connection type and enter the installation's host, port and device address. Enable elevated permissions only if battery control is required.

[Integrations-/Herstellerdokumentation](https://github.com/wlcrs/huawei_solar)

[Weitere Dokumentation](https://github.com/wlcrs/huawei_solar/wiki)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## hypontech

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Hypontech** · Profil / profile `hypontech` · Integrationsdomain / integration domain: hypontech


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob deine Anlage im Hypontech-Cloud-Konto online ist.
2. In HA Hypontech Cloud hinzufügen und dem Anbieter-Anmeldedialog folgen. Diese Anbindung erfordert keine lokale Modbus-Freigabe.
3. Anlagenzuordnung und Messwertalter prüfen; Cloud-Messwerte nicht ungeprüft für schnelle Regelung verwenden.

1. Check that your system is online in your Hypontech Cloud account.
2. Add Hypontech Cloud in HA and follow the provider login dialog. This connection does not require local Modbus enablement.
3. Verify site assignment and data age; do not use cloud readings for fast control without validation.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/hypontech/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## imeon

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**IMEON** · Profil / profile `imeon` · Integrationsdomain / integration domain: imeon_inverter


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. IMEON lokal ins Netzwerk bringen. OS One muss laut HA-Dokumentation mindestens Version 1.8.1.4 sein.
2. In OS One → Applications → ModuleAPI → Activate wählen (Aktivierungsschaltfläche beim Modul).
3. In HA den erkannten Imeon Inverter übernehmen oder manuell hinzufügen. Messwerte für PV und Speicher prüfen.

1. Connect IMEON to your local network. HA documentation requires OS One 1.8.1.4 or later.
2. In OS One → Applications → ModuleAPI → Activate (activation control on the module).
3. Use the discovered Imeon Inverter in HA or add it manually. Check PV and battery readings.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/imeon_inverter/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## indevolt

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Indevolt** · Profil / profile `indevolt` · Integrationsdomain / integration domain: indevolt


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Im eigenen Indevolt-System prüfen, welches Leistungsmodul und welche Batteriepakete installiert sind; Geräte entsprechend der Herstellerdokumentation ins Netzwerk bringen.
2. Die passende Indevolt-Integration in HA hinzufügen (Core oder Herstellerpaket je nach HA-Version und Modell); den angezeigten Geräteeinrichtungsdialog vollständig abschließen.
3. Geräteanzahl und Leistungswerte prüfen; Steuerung nur für das tatsächlich unterstützte Gerätemodell aktivieren.

1. Identify the installed Indevolt power module and battery packs; connect devices as described by the manufacturer.
2. Add the matching Indevolt integration in HA (core or vendor package depending on HA version and model), and complete its device setup dialog.
3. Verify device count and power readings; enable control only for the supported model.

[Integrations-/Herstellerdokumentation](https://docs.indevolt.com/docs/hardware/open-data/home-assistant/)

[Weitere Dokumentation](https://www.home-assistant.io/integrations/indevolt/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## kostal_plenticore

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Kostal Plenticore** · Profil / profile `kostal_plenticore` · Integrationsdomain / integration domain: kostal_plenticore


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Lokale IP im Router ermitteln und den PLENTICORE-Webserver im Browser öffnen. Prüfe den Zugang mit deinem autorisierten Benutzerkonto.
2. In HA Kostal Plenticore hinzufügen: IP und Webserver-Passwort eingeben. Installateurzugang erfordert laut HA-Dokumentation Master Key als Passwort und Service Code; nur wenn benötigt und autorisiert.
3. Für externe Batteriesteuerung ausschließlich die zum Modell passende KOSTAL-Anleitung und den tatsächlich gewählten Steuerpfad verwenden. Standardintegration und Modbus sind nicht automatisch dasselbe.

1. Find the local IP in the router and open the PLENTICORE web server. Verify access with your authorised account.
2. Add Kostal Plenticore in HA: enter IP and web UI password. Installer access requires the master key as password and service code according to HA documentation; only when required and authorised.
3. For external battery control follow the model-specific KOSTAL manual and selected control path. The standard integration and Modbus are not automatically the same.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/kostal_plenticore/)

[Weitere Dokumentation](https://documents.kostal.com/Interconnection-and-setup-of-several-KOSTAL-inverters/202308/en-GB/368191371.html)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## luxpower

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**LuxPower** · Profil / profile `luxpower` · Integrationsdomain / integration domain: luxpower


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Prüfe, ob der verwendete LuxPower-Dongle von deiner vorhandenen Integration unterstützt wird und im selben erreichbaren LAN ist.
2. IP-Adresse des Dongles und die erforderlichen Seriennummern am Gerät ablesen; nur im passenden LuxPower-Integrationsdialog eintragen. Port nach dessen Dokumentation (bei diesem Projekt 8000).
3. Die genaue Integrationsvariante prüfen; keine zweite Verbindung zu einem bereits angebundenen Dongle aufbauen.

1. Check that the LuxPower dongle is supported by your existing integration and reachable on the LAN.
2. Read the dongle IP and required serial numbers; enter them only in the matching LuxPower integration. Use its documented port (8000 for this project).
3. Verify the exact integration variant; do not establish a second connection to a working dongle.

[Integrations-/Herstellerdokumentation](https://github.com/ant0nkr/luxpower-ha-integration)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## midea_hec2

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**Midea Hiconics HEC2 · Wechselrichter (HA-Sensoren)** · Profil / profile `midea_hec2` · Integrationsdomain / integration domain: —


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Für HEC2 wurde kein verifizierter gerätespezifischer Menüpfad gefunden. Eine funktionierende externe HA-Anbindung ist Voraussetzung.
2. Prüfe in Herstelleroberfläche / vendor interface die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. No verified HEC2-specific menu path was found. A working external HA connection is required.
2. Check operation in Herstelleroberfläche / vendor interface. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## opendtu

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**OpenDTU** · Profil / profile `opendtu` · Integrationsdomain / integration domain: opendtu


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Im lokalen OpenDTU-Webinterface prüfen, ob alle Wechselrichter erkannt werden.
2. Wenn die bestehende Anbindung MQTT verwendet: Settings → MQTT; Broker, Zugang und Home Assistant MQTT Auto Discovery passend zum eigenen Broker konfigurieren. In HA MQTT einrichten.
3. Bei einer vorhandenen OpenDTU-Integration deren eigenen Dialog nutzen. PV-Leistung pro Wechselrichter und Summenbildung kontrollieren.

1. Check that all inverters appear in the local OpenDTU web interface.
2. If the existing connection uses MQTT: Settings → MQTT; configure broker, credentials and Home Assistant MQTT Auto Discovery for your broker. Set up MQTT in HA.
3. For an existing OpenDTU integration use its own dialog. Check individual inverter power and avoid duplicate totals.

[Integrations-/Herstellerdokumentation](https://www.opendtu.solar/firmware/configuration/mqtt_settings/)

[Weitere Dokumentation](https://www.home-assistant.io/integrations/mqtt/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## pvoutput

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**PVOutput** · Profil / profile `pvoutput` · Integrationsdomain / integration domain: pvoutput


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Im eigenen PVOutput-Konto das passende registrierte System und den API-Zugang prüfen.
2. PVOutput gemäß der HA-Dokumentation mit System-ID und den erforderlichen API-Daten einrichten. Hier werden Portalwerte abgefragt, kein lokaler Wechselrichter gesteuert.
3. Zeitstempel und Zeitzone prüfen; nicht als ungeprüfte Echtzeitregelungsquelle verwenden.

1. Check the registered system and API access in your own PVOutput account.
2. Configure PVOutput according to HA documentation using the system ID and required API credentials. This reads portal data; it does not control a local inverter.
3. Verify timestamps and time zone; do not use as an unverified real-time control source.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/pvoutput/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## rct_power

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**RCT Power** · Profil / profile `rct_power` · Integrationsdomain / integration domain: rct_power


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. RCT-Wechselrichter mit dem lokalen Netz verbinden und seine IP im Router prüfen.
2. RCT Power in HA hinzufügen: Host und tatsächlichen API-Port eintragen (Projektdokumentation nennt 8899 als Standard).
3. Leistung, Netz und Speicherwerte kontrollieren; Steuerbefehle nur nutzen, wenn sie in der vorhandenen Integration unterstützt werden.

1. Connect the RCT inverter to your local network and find its IP in the router.
2. Add RCT Power in HA: enter host and actual API port (project documentation gives 8899 as default).
3. Check PV, grid and battery readings; use control commands only when supported by the installed integration.

[Integrations-/Herstellerdokumentation](https://github.com/weltenwort/home-assistant-rct-power-integration)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## saj

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SAJ** · Profil / profile `saj` · Integrationsdomain / integration domain: saj


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob der SAJ-Wechselrichter bzw. Datenlogger eine von der SAJ-HA-Integration unterstützte lokale Weboberfläche besitzt.
2. Lokale IP im Router ablesen; SAJ entsprechend der HA-Dokumentation mit dieser Adresse konfigurieren. Cloud-Varianten nicht mit dem lokalen SAJ-Pfad verwechseln.
3. Die lokalen Leistungssensoren prüfen; dieser Pfad ist als Messwertquelle dokumentiert.

1. Check whether the SAJ inverter or logger exposes a local web interface supported by the SAJ HA integration.
2. Find the local IP in the router; configure SAJ with this address according to HA documentation. Do not confuse cloud variants with the local SAJ path.
3. Check local power sensors; this path is documented for readings.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/saj/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## senec

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SENEC.Home V2/V3** · Profil / profile `senec` · Integrationsdomain / integration domain: senec


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe die SENEC.Home-Baureihe und Firmware sowie die lokale IP-Adresse. Der Setup Assistant nutzt die verlinkte SENEC-Integration.
2. In HA den SENEC-Dialog öffnen; für ein lokales System die Adresse des Speichers bzw. Wechselrichters und den passenden Gerätetyp wählen. Bei Bedarf dokumentierte zusätzliche Anbieteranmeldung nutzen.
3. Zuerst Messwerte prüfen. Sicherheitsbedingte Herstellersperren niemals umgehen; Steuerfunktionen sind modell- und firmwareabhängig.

1. Check SENEC.Home series, firmware and local IP address. Setup Assistant uses the linked SENEC integration.
2. Open the SENEC dialog in HA; for a local system enter the storage/inverter address and matching device type. Use the documented additional provider login if required.
3. Check readings first. Never bypass manufacturer safety restrictions; control depends on model and firmware.

[Integrations-/Herstellerdokumentation](https://github.com/marq24/ha-senec-v3)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sigenergy

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Sigenergy** · Profil / profile `sigenergy` · Integrationsdomain / integration domain: sigenergy


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Für lokale Sigen-Anbindungen muss der Modbus-TCP-Server am passenden Sigen-Gerät in mySigen freigegeben sein; wenn die Option fehlt, den Installateur kontaktieren.
2. Lokale IP des dokumentierten Endpunkts ermitteln. Prüfe die Domain der tatsächlich installierten Sigenergy-Integration; die verlinkte Dokumentation kann einen anderen Domainnamen verwenden.
3. Integration nach deren Anleitung konfigurieren. Lesemodus beibehalten, bis Schreibfunktionen und sichere Betriebsgrenzen verifiziert sind.

1. Local Sigen connections require the Modbus TCP server on the appropriate device to be enabled in mySigen; contact the installer if the option is unavailable.
2. Identify the documented endpoint's local IP. Verify the installed Sigenergy integration domain; the linked project may use a different domain name.
3. Configure according to that integration's instructions. Keep read-only mode until write functions and safe operating limits are verified.

[Integrations-/Herstellerdokumentation](https://github.com/TypQxQ/Sigenergy-Home-Assistant-Integration)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sma

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SMA** · Profil / profile `sma` · Integrationsdomain / integration domain: sma


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Öffne die lokale Weboberfläche des SMA-Geräts und prüfe, ob dein Modell von der ausgewählten Integration unterstützt wird.
2. Bei der normalen SMA-Solar-Integration die lokale Adresse und das autorisierte Benutzerkonto verwenden. EnnexOS-Geräte sind dort nicht allgemein unterstützt.

1. Open the local web interface and verify that the selected integration supports the SMA model.
2. For the standard SMA Solar integration use the local address and an authorised account. EnnexOS devices are not generally supported by this integration.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/sma/)

### Modbus Manager (vorhandene Vorlage / existing template)

1. Im lokalen SMA-Webinterface das genaue Modell und die dokumentierte Modbus-TCP/SunSpec-Freigabe prüfen; nicht jedes SMA-Gerät unterstützt denselben Weg.
2. Vorhandene SMA-Vorlage des Modbus Managers passend zu Modell und Firmware wählen. Tatsächlichen Host, Port und Unit-ID eintragen; keine Standardwerte blind übernehmen.

1. In the local SMA web UI check the exact model and documented Modbus TCP/SunSpec enablement; not all SMA devices use the same method.
2. Select the existing SMA Modbus Manager template matching model and firmware. Enter actual host, port and unit ID; do not blindly use defaults.

[Modbus Manager – vorhandene Gerätevorlagen](https://github.com/TCzerny/ha-modbus-manager)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SolarEdge Cloud** · Profil / profile `solaredge` · Integrationsdomain / integration domain: solaredge


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob deine Anlage im SolarEdge-Monitoringportal online ist.
2. SolarEdge in HA hinzufügen und den aktuell angezeigten Anmeldeweg der Core-Integration nutzen; nicht pauschal einen alten API-Key voraussetzen.
3. Richtige Anlage und Aktualität der Cloud-Daten prüfen. Dieser Pfad benötigt keine lokale Modbus-Freigabe.

1. Check that your system is online in the SolarEdge monitoring portal.
2. Add SolarEdge in HA and use the core integration's current authentication flow; do not assume an old API key is always required.
3. Verify the correct site and freshness of cloud data. This path does not require local Modbus enablement.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/solaredge/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_local

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SolarEdge Local** · Profil / profile `solaredge_local` · Integrationsdomain / integration domain: solaredge_local


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Prüfe zuerst, welches Protokoll deine bereits installierte SolarEdge-Local-Integration verwendet. Der Profilname allein beweist keine Modbus-Kompatibilität.
2. Nur bei einer dokumentiert passenden lokalen SolarEdge-Modbus-Anbindung: SetApp → Site Communication → Modbus TCP aktivieren. Bei älteren Displaygeräten den entsprechenden Herstellerpfad verwenden.
3. IP, tatsächlich eingestellten Port und Geräte-ID auslesen und in der gewählten lokalen Integration eintragen. Nur einen Client verwenden, wenn der Wechselrichter darauf beschränkt ist.
4. Bei bestehender Verbindung nichts ändern. Daten und unterstützte Steuerfunktionen getrennt prüfen.

1. First identify the protocol used by your installed SolarEdge Local integration. The profile name alone does not establish Modbus compatibility.
2. For a documented compatible local SolarEdge Modbus connection only: SetApp → Site Communication → enable Modbus TCP. For older display models follow the corresponding vendor instructions.
3. Read the actual IP, port and device ID and enter them in the selected local integration. Use a single client if the inverter has that restriction.
4. Keep working connections unchanged. Verify readings and supported control functions separately.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/solaredge_modbus/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_modbus_multi

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SolarEdge Modbus Multi** · Profil / profile `solaredge_modbus_multi` · Integrationsdomain / integration domain: solaredge_modbus_multi


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Nur bei einer dokumentiert passenden lokalen SolarEdge-Modbus-Anbindung: SetApp → Site Communication → Modbus TCP aktivieren. Bei älteren Displaygeräten den entsprechenden Herstellerpfad verwenden.
2. IP, tatsächlich eingestellten Port und Geräte-ID auslesen und in der gewählten lokalen Integration eintragen. Nur einen Client verwenden, wenn der Wechselrichter darauf beschränkt ist.
3. Bei bestehender Verbindung nichts ändern. Daten und unterstützte Steuerfunktionen getrennt prüfen.

1. For a documented compatible local SolarEdge Modbus connection only: SetApp → Site Communication → enable Modbus TCP. For older display models follow the corresponding vendor instructions.
2. Read the actual IP, port and device ID and enter them in the selected local integration. Use a single client if the inverter has that restriction.
3. Keep working connections unchanged. Verify readings and supported control functions separately.

[Integrations-/Herstellerdokumentation](https://github.com/WillCodeForCats/solaredge-modbus-multi)

[Weitere Dokumentation](https://www.home-assistant.io/integrations/solaredge_modbus/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solaredge_nexis

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**SolarEdge Nexis · Wechselrichter (HA-Sensoren)** · Profil / profile `solaredge_nexis` · Integrationsdomain / integration domain: —


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Nexis-Kompatibilität ist nicht aus der Dokumentation älterer SolarEdge-Modelle ableitbar. Keine Modbus-Freigabe allein aufgrund des Profilnamens ändern.
2. Prüfe in SetApp die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. Nexis compatibility cannot be inferred from older SolarEdge documentation. Do not change Modbus settings solely based on the profile name.
2. Check operation in SetApp. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/solaredge_modbus/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solarlog

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Solar-Log** · Profil / profile `solarlog` · Integrationsdomain / integration domain: solarlog


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob der Solar-Log-Datenlogger im lokalen Netz erreichbar ist und die vom HA-Projekt unterstützte lokale Daten-Schnittstelle anbietet.
2. Lokale IP ermitteln; in HA Solar-Log entsprechend der dortigen Konfigurationsanleitung hinzufügen.
3. Prüfe, ob die gelieferten Werte einzelne Wechselrichter oder die gesamte Anlage darstellen; keine Summen doppelt erfassen.

1. Check that the Solar-Log data logger is reachable and exposes the local data interface supported by HA.
2. Identify its local IP and add Solar-Log according to HA configuration instructions.
3. Check whether readings represent individual inverters or the whole system; do not count totals twice.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/solarlog/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solarman

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Solarman (generisch)** · Profil / profile `solarman` · Integrationsdomain / integration domain: solarman


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe am Datenlogger, ob es sich um eine von deiner Solarman-Integration unterstützte Variante handelt. Der Logger und nicht zwingend der Wechselrichter ist der Netzwerk-Endpunkt.
2. IP-Adresse und Logger-Seriennummer aus Router und Geräteetikett ermitteln. In der passenden Solarman-Integration das exakte Geräteprofil wählen; der Port ist implementationsabhängig (klassischer Logger häufig 8899).
3. PV-, Netz- und Speicherwerte mit der Originalanzeige vergleichen. Keine fremden Registerprofile oder Schreibfunktionen ausprobieren.

1. Check whether your data logger variant is supported by the installed Solarman integration. The logger, not necessarily the inverter, is the network endpoint.
2. Obtain IP and logger serial from the router and label. Select the exact device profile in the matching Solarman integration; port varies by implementation (classic logger often 8899).
3. Compare PV, grid and battery data with the original display. Do not try unrelated register profiles or write functions.

[Integrations-/Herstellerdokumentation](https://github.com/StephanJoubert/home_assistant_solarman)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solax

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SolaX** · Profil / profile `solax` · Integrationsdomain / integration domain: solax


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe die vom HA-Projekt dokumentierte SolaX-Baureihe und ob die lokale Daten-Schnittstelle des Geräts bzw. Dongles verfügbar ist.
2. Lokale Adresse ermitteln, SolaX Power gemäß Integrationsdokumentation konfigurieren; für Modbus stattdessen das passende Modbus-Profil wählen.
3. Messwerte prüfen; die normale SolaX-Power-Integration nicht automatisch als Schreibschnittstelle behandeln.

1. Check the SolaX series documented by HA and availability of the local data interface on the device or dongle.
2. Identify its local address and configure SolaX Power as documented; for Modbus select the appropriate Modbus profile instead.
3. Verify readings; do not assume the standard SolaX Power integration provides write access.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/solax/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solax_modbus

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**SolaX Modbus** · Profil / profile `solax_modbus` · Integrationsdomain / integration domain: solax_modbus


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe anhand der SolaX-Modbus-Dokumentation, welche Verbindung (TCP oder geeigneter RS485-Anschluss) dein konkretes Modell unterstützt.
2. Bei Auswahl der vorhandenen SolaX-Integration: Verbindungsdaten, Gerätetyp und eindeutigen Präfix nach dem Dialog eintragen. Bei Modbus Manager stattdessen die mitgelieferte passende Vorlage verwenden.
3. Keine parallelen Verbindungen oder nicht bestätigten Ladebefehle einrichten.

1. Use SolaX Modbus documentation to determine the connection type supported by the exact model (TCP or suitable RS485).
2. If using the existing SolaX integration, enter connection details, device type and unique prefix as requested. If using Modbus Manager, use its existing matching template instead.
3. Do not configure parallel connections or unverified charging commands.

[Integrations-/Herstellerdokumentation](https://homeassistant-solax-modbus.readthedocs.io/en/stable/installation/)

### Modbus Manager (vorhandene Vorlage / existing template)

1. Modell und lokal unterstützten TCP- oder RS485-Adapter nach SolaX-Dokumentation bestimmen.
2. Vorhandene SolaX-Inverter-Vorlage des Modbus Managers auswählen; tatsächliche Verbindungsdaten eingeben. Keine zweite Modbus-Verbindung zu einem bereits funktionierenden Gerät anlegen.

1. Identify the model and supported local TCP or RS485 adapter using SolaX documentation.
2. Select the existing SolaX Inverter template in Modbus Manager; enter actual connection details. Do not create a second connection to a working device.

[Dokumentation](https://homeassistant-solax-modbus.readthedocs.io/en/stable/installation/)

[Modbus Manager – vorhandene Gerätevorlagen](https://github.com/TCzerny/ha-modbus-manager)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## solis

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Solis** · Profil / profile `solis` · Integrationsdomain / integration domain: solis


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Prüfe, welche Solis-Integration tatsächlich installiert ist. Bei SolisCloud-Anbindungen muss die Anlage im passenden Portal erreichbar sein.
2. Für die verlinkte SolisCloud-Integration API-Zugang im eigenen Konto gemäß deren Anleitung beantragen und im Integrationsdialog eintragen. Andere lokale Integrationen können abweichende Daten benötigen.
3. Cloud-Zeitstempel prüfen. Eine Cloud-Integration ist keine automatisch verfügbare lokale Batteriesteuerung.

1. Identify which Solis integration is installed. SolisCloud connections require the system to be reachable in the correct portal.
2. For the linked SolisCloud integration, request API access on your account as documented and enter it in the integration dialog. Other local integrations may require different values.
3. Check cloud timestamps. Cloud access does not imply local battery control.

[Integrations-/Herstellerdokumentation](https://solis.rhino-inquisitor.com/installation.html)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sonnen

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**sonnenBatterie** · Profil / profile `sonnen` · Integrationsdomain / integration domain: sonnenbatterie


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Lokale Adresse der sonnenBatterie aus dem Router ermitteln und die Weboberfläche öffnen.
2. Nur bei unterstützter tokenbasierter API v2: Dashboard → Software Integration → API-Token nach Dokumentation erzeugen bzw. übernehmen und im passenden HA-Dialog eintragen.
3. Ältere API-Varianten nicht blind umstellen. PV-, Batterie- und Netzwerte prüfen; Lesezugriff ist keine garantierte Schreibfreigabe.

1. Identify the sonnenBatterie local address in the router and open its web interface.
2. For a supported token-based API v2 only: Dashboard → Software Integration → obtain the API token as documented and enter it in the matching HA dialog.
3. Do not blindly migrate older API variants. Check PV, battery and grid readings; read access does not imply write permission.

[Integrations-/Herstellerdokumentation](https://github.com/Leonhard-Schwarz/ha_sonnenbatterie_v2)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sungrow_sg_cx

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`.

Bei einem zusätzlichen Wechselrichter nur dessen eigene PV-Leistung zuordnen; der Standort benötigt weiterhin eine gültige Haus-/Netzbilanz. / For an additional inverter map its own PV output only; the site still needs a valid household/grid balance.

**Sungrow SG-CX / CX-P2 · Stringwechselrichter** · Profil / profile `sungrow_sg_cx` · Integrationsdomain / integration domain: —


**Teilweise verifiziert – Modell-/Integrationsvariante prüfen / Partially verified – check model and integration variant**

1. Die SH-Hybrid-Anleitung ist kein bestätigter CX-Menüpfad. Nutze den modellgerechten Kommunikationsanschluss und eine vorhandene HA-Anbindung.
2. Prüfe in iSolarCloud die Betriebsbereitschaft. In HA Einstellungen → Geräte & Dienste die bereits bereitgestellten Leistungssensoren prüfen.
3. Im PV Manager „HA-Geräte neu einlesen“ wählen und die richtigen Sensoren dem Profil zuordnen. Keine nicht verifizierten Steuerfunktionen freigeben.

1. The SH hybrid guide is not a verified CX menu path. Use the model-specific communications endpoint and an existing HA connection.
2. Check operation in iSolarCloud. In HA Settings → Devices & services verify the existing power sensors.
3. In PV Manager re-read HA devices and map the correct sensors. Do not enable unverified controls.

[Integrations-/Herstellerdokumentation](https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## sungrow_sh

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Sungrow SH Wechselrichter** · Profil / profile `sungrow_sh` · Integrationsdomain / integration domain: sungrow


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Bei Sungrow SH mit WiNet-S/S2: iSolarCloud → Einstellungen → Gerät → Kommunikationsmodul → Einstellungen → Allgemeine Parameter → Modbus TCP 502 öffnen und übernehmen, falls dieser lokale Anschluss verwendet wird.
2. Die tatsächliche IP und Geräteadresse des gewählten Anschlusses ermitteln. Direkter LAN-Port und WiNet-Modul können unterschiedliche Endpunkte sein.
3. Bei Modbus Manager die zum Modell passende vorhandene SH-Vorlage verwenden. Bei einer funktionierenden Sungrow-Integration diese weiterverwenden. Keine parallelen Steuerungen einrichten.

1. For Sungrow SH using WiNet-S/S2: iSolarCloud → Settings → Device → communications module → Settings → Common parameters → open Modbus TCP 502 and apply, if using this local connection.
2. Identify the actual IP and device address of the selected endpoint. Direct LAN and WiNet can be different endpoints.
3. For Modbus Manager use an existing matching SH template. Reuse any working Sungrow integration. Do not set up competing controllers.

[Integrations-/Herstellerdokumentation](https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh)

[Weitere Dokumentation](https://sungrow-hass.kroper.uk/TROUBLESHOOTING/)

### Modbus Manager (vorhandene Vorlage / existing template)

1. Bei Sungrow SH mit WiNet-S/S2: iSolarCloud → Einstellungen → Gerät → Kommunikationsmodul → Einstellungen → Allgemeine Parameter → Modbus TCP 502 öffnen und übernehmen, falls dieser lokale Anschluss verwendet wird.
2. Die tatsächliche IP und Geräteadresse des gewählten Anschlusses ermitteln. Direkter LAN-Port und WiNet-Modul können unterschiedliche Endpunkte sein.
3. Bei Modbus Manager die zum Modell passende vorhandene SH-Vorlage verwenden. Bei einer funktionierenden Sungrow-Integration diese weiterverwenden. Keine parallelen Steuerungen einrichten.

1. For Sungrow SH using WiNet-S/S2: iSolarCloud → Settings → Device → communications module → Settings → Common parameters → open Modbus TCP 502 and apply, if using this local connection.
2. Identify the actual IP and device address of the selected endpoint. Direct LAN and WiNet can be different endpoints.
3. For Modbus Manager use an existing matching SH template. Reuse any working Sungrow integration. Do not set up competing controllers.

[Dokumentation](https://support.gridx.ai/de/articles/621966-sungrow-hybrid-sh)

[Modbus Manager – vorhandene Gerätevorlagen](https://github.com/TCzerny/ha-modbus-manager)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## tesla_powerwall

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Tesla Powerwall** · Profil / profile `tesla_powerwall` · Integrationsdomain / integration domain: powerwall


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe die Powerwall-Generation und ob das Gateway im lokalen Netz erreichbar ist. HA dokumentiert Powerwall 2 und Powerwall 3 mit Einschränkungen; Powerwall 1 nicht.
2. In HA das erkannte Tesla-Powerwall-Gerät übernehmen oder Tesla Powerwall manuell hinzufügen und dem Gateway-Dialog folgen.
3. PV-Leistung, Netzleistung und SoC prüfen. Die Core-Integration stellt nicht automatisch alle Ladeleistungs- und Batteriesteuerbefehle bereit.

1. Verify Powerwall generation and local gateway reachability. HA documents Powerwall 2 and Powerwall 3 with limitations, not Powerwall 1.
2. Use the discovered Tesla Powerwall in HA or add it manually and follow the gateway dialog.
3. Check PV power, grid power and state of charge. The core integration does not necessarily provide all charging and battery control commands.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/powerwall/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## victron_gx

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Victron GX** · Profil / profile `victron_gx` · Integrationsdomain / integration domain: modbus


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. GX Remote Console öffnen → Einstellungen → Integrationen → Modbus-TCP-Server → aktivieren. Bei älteren Venus-OS-Versionen unter Einstellungen → Dienste → Modbus TCP.
2. Lokale GX-IP und die für das konkrete Gerät ausgewiesene Unit-ID ermitteln. Die GX-Verbindung entsprechend der vorhandenen HA-Modbus-Konfiguration einrichten; das Profil liefert keine neuen Registervorlagen.
3. Zuerst Messwerte prüfen. Modbus nur im vertrauenswürdigen lokalen Netz verfügbar machen; ESS-Steuerung separat nach Victron-Dokumentation prüfen.

1. Open GX Remote Console → Settings → Integrations → Modbus TCP Server → enable. On older Venus OS: Settings → Services → Modbus TCP.
2. Find the local GX IP and the actual unit ID for the device. Configure the GX connection using the existing HA Modbus configuration; this profile does not provide new register templates.
3. Verify readings first. Restrict Modbus to a trusted local network; verify ESS control separately in Victron documentation.

[Integrations-/Herstellerdokumentation](https://www.victronenergy.com/media/pg/Cerbo_GX/de/configuration.html)

[Weitere Dokumentation](https://www.victronenergy.com/live/ccgx%3Amodbustcp_faq)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

## zeversolar

**PV-Manager-Pflichtrollen / Required profile roles:** `pv_power`, `real_load_power`.

Hauslast muss aus einer passenden, aktuellen Messquelle stammen; fehlende Werte nicht als 0 W behandeln. / Household load must come from an appropriate, current measurement source; do not treat missing values as 0 W.

**Zeversolar** · Profil / profile `zeversolar` · Integrationsdomain / integration domain: zeversolar


**Dokumentationsbasierte Hinweise / Documentation-based notes**

1. Prüfe, ob dein Zeversolar-Datenlogger die von der HA-Integration unterstützte lokale Schnittstelle bietet.
2. Lokale Adresse ermitteln; Zeversolar nach HA-Dokumentation hinzufügen.
3. Leistung und Ertrag bei aktivem Wechselrichter kontrollieren; keine Batteriesteuerung aus der reinen Messwertanbindung ableiten.

1. Check that your Zeversolar logger exposes the local interface supported by HA.
2. Find the local address and add Zeversolar according to HA documentation.
3. Verify power and yield while the inverter is active; do not infer battery control from monitoring.

[Integrations-/Herstellerdokumentation](https://www.home-assistant.io/integrations/zeversolar/)

Nach erfolgreicher Anbindung: [Anlage in Betrieb nehmen](inbetriebnahme.md).

