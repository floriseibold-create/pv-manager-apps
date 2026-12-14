<div class="breadcrumb">

[Handbuch](README.md) / Referenz

</div>

<div class="kicker">

Referenz · Version 0.5.5.1

</div>

# Technischer Prüfbericht

Übernommene ausführliche Quellenauswertung und offene Abnahme.

**Version 0.5.4.116 · Deutsch · 13. Dezember 2026**

[Zur Übersicht](README.md)

## 1. Verbindliche Quelle

`ha_pv_manager_v0.5.4.116_complete_eos_native_multidevice(1).zip`

SHA-256: `4133f8329822647583e7daf31025438375d02dbfa949624a8a7946437a0371f2`

Das Manifest der Integration und die App-Konfiguration melden beide 0.5.4.116. Untersucht wurde der entpackte Release-Quellcode. Historische Merge-Spezifikationen sind keine Autorität für das aktuelle Verhalten. Das Originalarchiv und seine Softwaredateien wurden nicht verändert.

<div class="tablewrap">

| Thema                           | Primärquellen im Release                                                                                                                                                                  |
|---------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Installation / Update / Setup   | `README.md`, `install.sh`, `pv_manager_setup/config.yaml`, `pv_manager_setup/app/server.py`, `index.html`, `setup-guide.js`                                                               |
| Standardwerte, UI und Optionen  | `custom_components/pv_manager/const.py`, `models.py`, `config_flow.py`, `number.py`, `switch.py`, `select.py`, `translations/de.json`                                                     |
| Regelung, Messwerte, Sicherheit | `engine.py`, `coordinator.py`, `accessor.py`, `constraints.py`, `commands.py`, `energy_planner.py`, `balancing.py`, `battery_soc.py`, `site_power_budget.py`                              |
| Gruppenlastmanagement           | `group_load_config.py`, `group_load_management.py`, `group_load_bridge.py`, `group_load_api.py`                                                                                           |
| Gerätekatalog                   | `profiles/*.xml`, Profilparser und XSD; [generierter Katalog](geraeteprofile.md)                                                                                                          |
| Dashboard, Portal               | `dashboard.py`, `frontend/pv-manager-cards.js`, `pv-manager-ui-kit.js`, `pv-manager-portal.js`, `pv-manager-portal-ui.js`, `vehicle_portal.py`, `portal_schedule.py`, `portal_billing.py` |
| EOS                             | `RELEASE_0.5.4.116.md`, `eos_bridge.py`, `strategic_live.py`, native EOS-Module und Vertragsfixtures                                                                                      |
| Entwicklung und Tests           | `ARCHITECTURE.md`, `requirements-test.txt`, `regression_tests/`, `tests_ha/`, `portal_tests/`, `group_tests/`, `simulation/`, `validation/`                                               |

</div>

Relative Python-Pfade in der Tabelle beziehen sich auf `custom_components/pv_manager/`, sofern nicht anders angegeben. Der Releasebericht enthält Links auf festgeschriebene upstream-EOS-Quellrevisionen; diese wurden für die vorliegende Dokumentation nicht erneut extern verifiziert.

## 2. Ergebnis der Dokumentationserstellung

- Beide deutschen Handbücher, Schnellstart, Parameterindex, Entwicklerhandbuch, Profilkatalog und dieses Prüfprotokoll erstellt.
- 245 Einträge aus Default-Dictionaries, HA-Optionen/Number-Spezifikationen und Policy-Modellwerten extrahiert und beschrieben. Ergänzende Tabellen: Laufzeitzustände, Versorgungsgruppen, Logging/Zugang und EOS-Modellwerte. [Maschinenlesbarer Abzug](quellen/parameter-rohdaten.json).
- 227 XML-Profile (49 Wechselrichter, 56 Speicher, 38 Wallboxen, 22 Fahrzeuge, 59 Wärmepumpen, 2 Verbraucher, 1 Prognose) inventarisiert. Dies ist keine Hardware-Kompatibilitätszertifizierung.
- 11 Offline-Renderings der Originaloberflächen in Chromium bei 390 CSS-Pixeln und Skalierung 2. [Renderprotokoll](bilder/renderprotokoll.json). Die geprüften Renderläufe melden keine JavaScript-Pageerrors. Das ist kein End-to-End-Nachweis.
- Das HA-Frontend wurde durch einen isolierten Host mit approximierten HA-Icons ersetzt; Daten, WebSocket-Antworten und Setup-API stammen aus Fixtures. Nicht alle dynamischen Funktionen sind in diesen Renderings bedienbar; unter anderem können Einstellungen und Planung mangels vollständiger simulierter Backend-Daten eingeschränkt sein. Keine Bilder von privaten Anlagen oder echter Telemetrie enthalten.
- Markdown mit relativen Bildpfaden für GitHub. Kein PDF und keine englische Übersetzung in dieser Reviewphase.

## 3. Abgrenzung und bekannte offene Punkte

Dies ist ein **fachlicher Prüfentwurf**, kein freigegebenes Benutzerhandbuch. Der reale HA-OptionsFlow, die tatsächlichen Entity-Namen und jeder Klickpfad wurden nicht gegen einen laufenden HA-Core ausgeführt. Die Renderings dokumentieren Karten und Setup-Ansichten, keine vollständig nachgebildete HA-Navigation. Der EOS-Dialog und Hardware-/Gruppendialoge benötigen zusätzliche Live-Ansichten für eine vollständige bebilderte Schritt-für-Schritt-Anleitung. Die UI-Pfade und Parameterwirkung sind aus Code und Übersetzungen abgeleitet, nicht vollständig dynamisch nachgewiesen. Interne Schlüssel, deren Wertebereich oder aktive Wirkung nicht belegt ist, sind gekennzeichnet. Es besteht kein Anspruch, alle herstellerspezifischen XML-Attribute, EOS-upstream-Optionen oder sämtlichen dynamischen Portal-Felder abgedeckt zu haben.

Insbesondere: `grid_signal_*` sind Kompatibilitätsfelder; keine aktuelle Netzwarn-Regelung versprechen. `balance_hold_hours` und `balance_cycles` existieren im Policy-Modell, doch der Coordinator setzt 2 h und 0 zusätzliche Zyklen für den heutigen Sicherheitszeitpfad und modelliert eine einzelne Vollladung. Keine ältere Mehrzyklus-Spezifikation als aktiven Ablauf dokumentieren. EOS-Thermalplan = Vorwärmberatung, keine vollständige direkte WP-Steuerung.

Der mitgelieferte Releasebericht nennt 25 neue native Vertrags-/Transporttests, 124 bestandene gezielte Tests, 623 bestandene breit ausgeführte Tests und einen bekannten Fehlschlag `test_grid_defers_winter_and_preserves_powercharge_and_pv` (bereits 0.5.4.114/115). Diese Zahlen überlappen sich und wurden **nicht** für diesen Dokumentationsauftrag erneut ermittelt. Der Bericht weist zudem auf fehlenden echten EOS-0.4-Server, HA-Core und Hardwarebetrieb hin. Dieser bekannte Testfehler muss bei technischer Freigabe überprüft werden.

## 4. Abnahme auf echtem Home Assistant

Die folgenden Punkte sind absichtlich noch offen. Hardwaretests nur in einer sicheren, geeigneten Installation und unter Beachtung unabhängiger elektrischer Schutzeinrichtungen durchführen.

- \[ \] Installation/Update mit Backup; App-, Manifest- und laufende Integrationsversion kontrollieren.
- \[ \] Mapping für jeden einzelnen WR, Speicher, EVSE, Fahrzeug, Netzpunkt, Prognose und gegebenenfalls WP prüfen; Datenfrische, Vorzeichen und Einheiten bestätigen.
- \[ \] Mobile HA-Dashboardnavigation und alle im Handbuch beschriebenen UI-Bezeichnungen vergleichen; Setup- und EOS-Dialoge mit realen Bildschirmansichten ergänzen.
- \[ \] Parameterpfade, Formulare, dynamische Felder und Default-vs.-Restore-Verhalten mit der tatsächlich installierten Version abgleichen.
- \[ \] Beobachtungsmodus, Automatik und sichere manuelle Stopps prüfen; ohne Live-Freigabe keine Hardwareversuche aus den Dokumentationsbeispielen ableiten.
- \[ \] EV: Start, Stopp, erneutes Einstecken, bekannte und unbekannte Fahrzeuge, fehlender SoC, harte Mindest-Abfahrt, getrennte Netzfreigabe, Powercharge und dessen Ende prüfen.
- \[ \] Speicher: physisches SoC-Fenster, nutzbares Tagesziel, Temperaturgrenzen und sichere Rückstellung nach Balancing/Forced-Modus bestätigen.
- \[ \] Standort- und Gruppenbudgets einschließlich Phasenabbildung, Messungsausfall und unabhängige Hardware-Failsafes fachkundig verifizieren.
- \[ \] EOS zuerst Shadow: native/GENETIC-Erkennung, eindeutige Geräte-IDs, Forecast/Tarife, Readback, Planalter, unvollständiger Plan, lokaler Fallback; aktive Stellgrößen erst nach Prüfung zulassen.
- \[ \] Wärmepumpe: vorhandene Messwerte, tatsächliche Leistungsgrenze, COP-/Zonenmodell, separate Warmwasserplanung und lokale Komfort-/Hygiene-/Frostschutzbedingungen prüfen. Keine ungetestete direkte thermische Steuerung aktivieren.
- \[ \] Diagnoseexport, Benutzerrechte, Fahrzeugportal und Abrechnung mit Testdaten abnehmen; sensible Daten vor Weitergabe prüfen.
- \[ \] Bekannten Regressionstest nachprüfen, deutsche Handbücher fachlich korrigieren/freigeben; erst danach EN-Übersetzung und gegebenenfalls PDF erzeugen.

## 5. Reproduzierbarkeit

`quellen/render_mobile.py` reproduziert die dokumentierten Offline-Browser-Renderings aus dem entpackten Release und enthält nur die Rendering-Fixtures/Hostanpassungen. Python, Playwright und Chromium werden benötigt. Beispiel:

``` bash
python quellen/render_mobile.py /pfad/zum/entpackten-release ./bilder
```

Das Skript verwendet standardmäßig `/usr/bin/chromium`; auf anderen Systemen kann der Pfad anzupassen sein. Kein Aufruf eines realen HA-Servers oder einer Hardware erfolgt. Quellenreferenzen und die maschinenlesbare Extraktion sollen den fachlichen Review erleichtern; sie ersetzen keine Prüfung der jeweiligen Regelpfade.

<div class="page-nav">

[← Dokumentationsstand und Quellen](quellen.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
