<div class="breadcrumb">

[Handbuch](README.md) / Referenz

</div>

<div class="kicker">

Referenz · Version 0.5.5.1

</div>

# Entwicklerhandbuch

## Release bauen

tools/build_payload.py gleicht das Manifest mit der App-Version ab. tools/build_release.py verpackt die geprüften Quellen und erstellt die SHA-256-Datei. Der Docker-Build verwendet dasselbe eingebettete Paket auf beiden Architekturen.

Technischer Anhang für Architektur, Hardwareprofile, EOS und Tests.

Version 0.5.4.116 · nachrangiger technischer Reviewentwurf. Beschreibt vorhandene Komponenten; `ARCHITECTURE.md` enthält zusätzlich Zielarchitektur und offene Refactorings, die nicht automatisch als implementiert gelten.

## 1. Komponenten und Verantwortlichkeit

<div class="flow">

<div>

Home Assistant / Geräteprofile

</div>

↓

<div>

Normalisierung · Energiebilanz

</div>

↓

<div>

Constraints · Tagesplanung · EOS-Validierung

</div>

↓

<div>

Gemeinsames Budget · Ausgabeautorität

</div>

↓

<div>

Adapter · Commands · Readback

</div>

</div>

Das Diagramm ist eine logische Übersicht, keine vollständige Python-Aufrufsequenz. Coordinator orchestriert weiterhin viele Teilpfade. Die Ausgabeautorität bleibt lokal; EOS ist nicht direkt mit den Aktoren verbunden.

<div class="tablewrap">

| Modul                                                                                          | Aufgabe                                                   |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| `__init__.py`, `runtime.py`, `configuration_migration.py`                                      | HA-Einbindung, Lebenszyklus, Migration                    |
| `const.py`, `models.py`, `device_config.py`                                                    | Einstellungen, Defaults, Datenmodelle                     |
| `profiles.py`, `profiles/`, `resolver.py`, `device_bindings.py`                                | Gerätebeschreibung, Mapping und Identität                 |
| `accessor.py`, `measurements.py`, `energy_balance.py`, `live_measurements.py`                  | Eingangswerte, Quellen, Zeitstempel, normalisierte Bilanz |
| `engine.py`, `constraints.py`, `energy_planner.py`                                             | lokale Fachstrategie und Deadline-/Energiebedarfe         |
| `site_planner.py`, `site_power_budget.py`, `allocation.py`, `resource_pipeline.py`             | Standortplanung und Allokation                            |
| `ev_session.py`, `ev_session_executor.py`, `ev_execution.py`, `ev_transport.py`                | Sitzungs-/Ausführungspfade, EV-Steuerung                  |
| `wallbox_adapter.py`, `phase_control.py`, `shelly_phase.py`                                    | Gerätefähigkeiten, Quantisierung und Phasenpfad           |
| `output_safety.py`, `execution_authority.py`, `commands.py`, `electrical_limits.py`            | Ausgabegrenzen, Freigabe, Dispatch und Readback           |
| `battery_soc.py`, `battery_power_limits.py`, `balancing.py`                                    | SoC-Fenster, Leistung und Wartungsautomat                 |
| `vehicle_learning.py`, `adaptive_learning.py`, `mobility_learning.py`, `vehicle_thermal*.py`   | operative und beobachtende Lernpfade                      |
| `eos_bridge.py`, `eos_native.py`, `eos_official.py`, `eos_forecast.py`, `eos_device_compat.py` | EOS-Kommunikation/Vertragsprüfung                         |
| `strategic_live.py`, `strategic_planner.py`, `plan_comparison.py`                              | strategischer Plan, Freigaben, Vergleich                  |
| `group_load_*`                                                                                 | Hierarchische Versorgungsgrenzen und Gruppensteuerung     |
| `vehicle_portal.py`, `portal_access.py`, `portal_schedule.py`, `portal_billing*.py`            | Benutzerrechte, Kalender, Energie-/Kostenansicht          |
| `sensor.py`, `number.py`, `switch.py`, `select.py`, `time.py`, `button.py`, `services.yaml`    | HA-Oberfläche und externe Dienste                         |
| `dashboard.py`, `dashboard_assets.py`, `frontend/`, `translations/`, `i18n/`                   | Karten, UI, Übersetzungen                                 |
| `decision_log.py`, `raw_trace.py`, `diagnostics.py`                                            | Diagnose und Reproduktion                                 |
| `pv_manager_setup/app/server.py`, `index.html`, `setup-guide.js`                               | Ingress-App, Gerätesetup, Updater und EOS-Editor          |

</div>

## 2. Geräteprofile und neue Hardware

Der [Profilkatalog](geraeteprofile.md) ist direkt aus den XML-Dateien generiert. Profil-ID, physische Geräte-ID und HA-Entity-ID sind unterschiedliche Dinge. Die Rollen bezeichnen kanonische Mess-/Steuergrößen; Profile beschreiben Namensmuster, Domänen, Einheiten, Ausschlüsse, Statusmapping, Fähigkeiten und ggf. Transport. Eine XML-Datei allein beweist weder Kompatibilität noch sichere elektrische Steuerung.

### Vorgehen

1.  Vorhandene HA-Integration und tatsächliche Gerätezustände dokumentieren, einschließlich `unavailable`, Einheiten, Zeitstempel, Messbereich, Readback und Fehlerverhalten. Schreibrollen gesondert prüfen.
2.  Ein ähnliches Profil wählen; vorhandenes Schema/Parser (`profiles.py`) prüfen. Neue stabile ID verwenden und vorhandene IDs/Rollen nicht unkontrolliert umbenennen. Keine sensitiven Entities oder IPs in ein allgemeines Profil hartcodieren.
3.  Messrollen, erforderliche/optionale Felder, Statusmap und capabilities deklarieren. Für einen reinen Monitor keine nicht vorhandene Stellmöglichkeit erfinden.
4.  Normalisierung prüfen: W/kW, A, positive/negative Flüsse, relative/absolute SoC-Skala, Zeitfrische und Plausibilitätsbedingungen. Bei fehlenden Daten nicht still 0 annehmen.
5.  Befehlsrollen/Transport mit Verifikation und sichere Grenzen ergänzen. Start, Stop und Sollwert nicht als identische Fähigkeit annehmen. Herstellerlogik soweit vorhanden über das Profil halten; Restabhängigkeiten im Kern offen dokumentieren.
6.  Resolver-Test, Normalisierungstest, Capability-/Grenztest, Session-/Fehler-/Recoverytest und Multi-Device-Konflikttest schreiben. Vor Live-Abnahme nur simulierte HA-Service-Callbacks verwenden.
7.  Dokumentation und Übersetzungen, Setup-Katalog, Migrationen und Payload prüfen. Änderungen an UI-Karten sowohl im HA-Dashboard als auch im Fahrzeugportal auf Mobilgeräten testen.

Konkretes Beispiel: `tuya_dewall.xml` beschreibt Status und das `metrics`-Attribut. Die Werte der Phasen und Leistung müssen mit dem kanonischen Ladezustand, Skalierung und Frische verknüpft werden. Ein letzter Istwert aus einer früheren Ladesitzung ist kein Beweis für neue Ladung. Das Profil `sungrow_sbr_via_sh.xml` beschreibt die spezifische SoC-/Leistungssemantik; das darf nicht als allgemeine Semantik aller Sungrow-Integrationen verallgemeinert werden.

## 3. Regelung und Sicherheitsinvarianten

- Leistungsbedarf und Energiebudget auseinanderhalten. Die lokale Sollwertbildung muss alle betroffenen Grenzen berücksichtigen: Gerät, Fahrzeug, Phase, Standort, Gruppe, aktuelle Messqualität und aktive Vorgaben.
- Deadline-Bedarf, Ziel und optionalen Überschuss getrennt planen. Vor der Deadline physikalisch nicht aufnehmbare oder erst danach verfügbare Energie zählt nicht als sichere Erfüllung. Unlösbarkeit sichtbar machen.
- Vor jeder Ausgabe die tatsächliche Bindung, Hardwarelimit und Autorität verifizieren. Identitätswechsel, Unplug, Fehler, Stop und Override-Exit dürfen nicht durch alte START-Transaktionen rückgängig gemacht werden.
- Sollwert, geschriebener Wert, Readback und gemessene Leistung getrennt halten. Identische Cloud-Befehle nicht blind wiederholen. HA-State-Lesen ist nicht dasselbe wie aktiver Hersteller-API-Read.
- Standortbudget konservativ reservieren: nicht bestätigte Ausgabe/Absenkung gibt kein Budget automatisch frei. Ein fehlender Messwert darf keinen zusätzlichen Spielraum erzeugen. Gruppenbudgets beachten physische Phasen und Elternlimits.
- Observer muss ohne Aktorbefehle auskommen. Kein STOP als verdeckter Schreibpfad; vorher sicher deaktivieren. Native Geräteprogramme bleiben außerhalb dieser Sperre.
- Thermische Pflichtgrenzen nicht für optionale Energieoptimierung unterschreiten. Elektrische Leistungsgrenzen inklusive Heizstab sind vor Temperaturerhöhung erforderlich.
- Schutzfunktionen der Hardware bleiben unabhängig. Kein Softwaretest allein belegt Schütz-/RCD-/Leitungsschutz oder sichere 1P/3P-Umschaltung.

## 4. Lernen und Simulation

Die operative Fahrzeuglernung (`vehicle_learning.py`) aggregiert Fahrten/Tagesgruppen, arbeitet mit gewichteten Mitteln/Medianen und zeitlich begrenzten Referenzwerten. `adaptive_learning.py` verarbeitet geeignete Tagesdatensätze, verwendet u. a. robuste Mittelwerte und berechnet adaptive Überschussgrenzen. `mobility_learning.py` enthält einen getrennten Shadow-Lerner mit gewichteten Quantilen, Merkmalen und Ähnlichkeitsbewertung. `vehicle_thermal.py` simuliert einen vereinfachten thermischen Zustand und Energiebedarf; dies ist kein direktes BMS-Modell. Die Zusatzlernung darf nicht automatisch an Stelle der bisherigen operativen Planung treten.

Tests müssen bekannte echte Fehlerfälle und Grenzkombinationen einschließen: neue/alte Sitzung, Gast, Wallbox unbekannt, hohe Leistung bei stale Netzsensor, Phasenwechsel mit unbestätigter Nullleistung, verfehlte Abfahrt, schlechte Prognose, Powercharge-Exit, Neustart im Balancing und gleichzeitig mehrere Ressourcen. Für Simulation und Replay eine virtuelle Uhr, reproduzierbare Inputs und Fake-Aktoren verwenden.

## 5. EOS-Schnittstelle 116

Die native API wird über OpenAPI/Servermerkmale erkannt. Nur wenn OHMRAKEL42 die Run-API anbietet, wird `POST /v1/energy-management/run` für die native Mehrgeräteplanung verwendet. Ältere GENETIC-/Kompatibilitätspfade bleiben erhalten. EOS besitzt Gerätemodell und technische Profile. Die PV-Manager-Planung sendet frische SoC, PV-/Last-/Tarifreihen und bestätigte Verfügbarkeit/Abfahrtsgrenzen für stabile IDs, ohne die Gerätekonfiguration pro Run neu zu schreiben.

Antwortvalidierung: Zuordnung zum eigenen POST, Zeitachse und Laufzeit, erste Teilperiode, SoC-/Kapazitätsgrenzen, vollständige Geräte-/Kontrollserien, Betriebsmodus und Forecast-Readback. Die native Prediction-Reihe enthält vollständige Zeitschrittenergien; nur die erste simulierte/angezeigte Periode wird um ihren verstrichenen Anteil verkürzt. Keine Planübertragung eines einzelnen EV auf mehrere EVs. Für Geräte werden ausführbare lokale PV-Ladefreigabe, Speicherentladefreigabe und EV-Leistungsobergrenze geprüft. Nicht ausführbare Netzladung des Speichers, Export-/Peak-Shaving-/Teil-Entladeanweisungen sind keine direkten Befehle.

Für Wärmequellen stellt die Integration stabile Kandidaten und Messrollen bereit. `GET /v1/energy-management/thermal-plan` liefert Wärmefahrpläne für konfigurierte Quellen. Der Verbraucherpfad prüft ID, Zone, Gültigkeit und Beobachtungszeit; thermischer Fahrplan ist kein elektrischer Sollwert. Bei aktivierter lokaler Thermik darf die Priorität bereits zulässiger Vorwärmung steigen. Native Wärme-/Appliance-Planung kann elektrische Empfehlungen in reine Diagnose versetzen, wenn die gekoppelte Last nicht zuverlässig ausgeführt wird. Parallel konfigurierte EOS-HA-Direktsteuerung wird beim nativen Run abgewiesen. Siehe `RELEASE_0.5.4.116.md` für upstream-Commit-Vertragsquellen; diese wurden hier nicht erneut gegen einen Live-Server geprüft.

## 6. Tests, Regression, Release

Das Release enthält `requirements-test.txt`, `tools/run_regression_gate.py`, `tools/build_payload.py`, `tests_ha`, `regression_tests`, `portal_tests`, `group_tests`, `simulation`, `seasonal_inputs` und historische Simulationsergebnisse. Die README beschreibt eine HA-2026.8.1/Python-3.14-Umgebung. In einer isolierten Arbeitskopie (nicht auf einer laufenden Anlage):

``` bash
uv python install 3.14
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements-test.txt
.venv/bin/python tools/build_payload.py
.venv/bin/python tools/run_regression_gate.py
```

Für reine Dokumentationsarbeit `build_payload.py` nicht ausführen; es gehört zum Releasebau. Der Gate-Runner trennt HA-Tests und Legacy-Stub-Skripte. Goldens nicht automatisch an Fehlschläge anpassen. Historische Berichte sind nicht neue Prüfergebnisse.

Der Releasebericht 116 meldet 25 neue native Vertrags-/Transporttests, 124 bestandene gezielte Tests, in der breiten lokal ausführbaren Suite 623 bestandene und einen bekannten Fehlschlag `test_grid_defers_winter_and_preserves_powercharge_and_pv`; die Zahlen überlappen. 540 Dateien im eingebetteten Payload wurden laut Bericht abgeglichen. Der Bericht weist ausdrücklich darauf hin, dass kein laufender EOS-0.4-Server, kein HA Core und keine reale Wärmepumpe/Wallbox geprüft wurden. Ein neuer geschlossener EOS-0.4-Physiksimulator fehlt.

## 7. Dokumentation bei weiteren Releases

Manifestversion und Setupversion prüfen. Bei Parameteränderung sowohl Default, Form-/Number-Validierung, Migration, Laufzeitverwendung und Übersetzung als auch Beispiel/Wechselwirkung aktualisieren. Referenzwerte dürfen nicht allein aus alten README-Texten übernommen werden. Mobile Renderings erneut aus dem neuen Bundle mit anonymen Fixtures erstellen. Erst nach bestandenem Fachreview englische Übersetzung und PDF veröffentlichen.

<div class="page-nav">

[← Geräteprofile](geraeteprofile.md)[Dokumentationsstand und Quellen →](quellen.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
