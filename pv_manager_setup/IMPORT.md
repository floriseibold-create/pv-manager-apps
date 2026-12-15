# Anlagenimport – evcc (Vorabversion 0.5.6.1)

## Vorbereitung

1. In evcc die Datenbank über die Backup-Funktion herunterladen. Bei dateibasierter Einrichtung auch die evcc.yaml sichern. Bei gemischter Einrichtung beide Dateien verwenden.
2. In Home Assistant den PV Manager Setup Assistant auf 0.5.6.1 aktualisieren.
3. Im Geräteauswahlschritt **Bestehende Anlage importieren · evcc** aufklappen.
4. YAML (max. 1 MB) und/oder SQLite-Datenbank (max. 12 MB) auswählen. **Importvorschau** drücken.
5. Die vorgeschlagenen Profile, Verbindungen und Prüfinformationen kontrollieren. Fehlende Profile manuell wählen. Nur gewünschte Geräte markieren.
6. **Ausgewählte Geräte in Entwurf übernehmen** bestätigen und die normale Einrichtung fortsetzen.
7. Vor aktiver Regelung evcc stoppen; bei exklusivem Modbus-Zugriff bereits vor der Geräteprüfung. Erst nach geprüften Messwerten die PV-Manager-Regelung aktivieren.

## Umfang

- YAML-Geräte, moderne evcc-SQLite-Geräte aus `configs.value` (JSON) und beide zusammen.
- PV- und Batteriesensoren, Wallboxen, Fahrzeuge, explizite Ladepunktzuordnungen.
- Modbus-TCP Host, Port und Unit-ID, sofern unterstützt. Serielle/RTU-Verbindungen werden nicht stillschweigend in TCP umgewandelt.
- 308 deklarative XML-Aliasse für 123 vorhandene Profile, darunter Huawei, Sungrow, Fronius, SMA, GoodWe, viele Wallboxen und Fahrzeuge. [Vollständiger Abgleich mit 519 evcc-Template-Dateien](IMPORT_CATALOG.md).
- Die Vorschau zeigt erforderliche Home-Assistant-Schnittstellen und sortiert Profilvorschläge nach vorne. Mehrdeutige Geräte werden nicht vorausgewählt. Profile mit bereits vorhandener Schnittstelle als Voraussetzung können eine manuelle Installation benötigen. OCPP und thermische Geräte werden gesondert behandelt.
- Netzsensoren, Akku-SoC-Grenzen, Kapazitäten, Ladeleistungen, Phasen und Stromgrenzen als Prüfinformationen. Einstellungen mit Regelwirkung werden nicht automatisch übernommen.
- Der normale Geräteassistent installiert fehlende HA-Integrationen erst im bestätigten Einrichtungsablauf.

Die Daten werden lokal verarbeitet, nicht an einen Cloud-Dienst übertragen. Passwörter, Tokens und fremde Regeln werden nicht in den Entwurf kopiert. Die Upload-Dateien werden nicht gespeichert. Der Import verändert weder die evcc-Installation noch die laufende PV-Manager-Regelung.

## Grenzen

Die Funktion ist für die Ersteinrichtung gedacht; bestehende konfigurierte PV-Manager-Anlagen erhalten nur eine Vorschau. Ältere Datenbankvarianten ohne JSON-Werte in `configs` werden abgelehnt; YAML ist die Alternative. Große Datenbank-Backups über 12 MB werden noch nicht unterstützt. Eine Datenbank mit fehlenden oder nur über andere evcc-Einstellungen definierten Zählerrollen kann manuelle Zuordnung erfordern. Tarife, historische Lade-/Verbrauchsdaten und Lernmodelle werden noch nicht importiert. Weitere Quelladapter (openWB, EOS, ioBroker und andere) folgen separat.

Die 25 lokalen Import- und Alias-Tests sind bestanden. Die 308 XML-Aliasse und die 519 CSV-Einträge wurden zusätzlich gegen den tatsächlich ausgelieferten Payload bzw. die XML-Zuordnungen geprüft; JavaScript-Syntax geprüft. Ein vollständiger Durchlauf auf einem realen evcc-/Home-Assistant-System, insbesondere mit Huawei-Hardware, steht noch aus.

Die eigentliche PV-Manager-Integration bleibt unverändert auf 0.5.5.1; die App enthält denselben verifizierten Payload.

Quellen: [evcc Konfiguration](https://docs.evcc.io/de/reference/configuration/), [Huawei SUN2000](https://docs.evcc.io/de/meters/huawei-sun2000-hybrid-inverter/), [evcc Quellcode zur Datenbank](https://github.com/evcc-io/evcc/blob/master/util/config/config.go).
