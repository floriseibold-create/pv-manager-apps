# Entwicklungsstand und Übergabe

Stand: 15.12.2026

Arbeitszweig: `feature/inverter-setup-guides`. Änderungen hier speichern, nicht ohne ausdrückliche Freigabe nach `main` übernehmen oder veröffentlichen.

## Vorhandener Stand

Der Zweig enthält gegenüber main fünf bisherige Commits mit `handbuch/wechselrichter-einrichtung.md`, Änderungen an `handbuch/geraeteprofile.md` und `pv_manager_setup/app/setup-guide.js`. Laut bisheriger Arbeitsübergabe sind 49 Wechselrichterprofile und Huawei LUNA2000 dokumentiert; Vollständigkeit und praktische Funktion sind noch zu prüfen.

## Offene Aufgaben (in dieser Reihenfolge)

- [ ] Für alle Wechselrichterprofile und LUNA2000 jeden relevanten Einrichtungsschritt prüfen, nicht nur Modbus-Freischaltung: z. B. Netzwerk, Berechtigungen, Schnittstellen, Gerätekonfiguration und Softwareintegration, soweit jeweils erforderlich.
- [ ] Direkt unter dem jeweiligen Schritt im Handbuch einen verifizierten Link zur offiziellen Hersteller- oder Softwaredokumentation ergänzen. Möglichst exaktes Kapitel, Anker oder PDF-Seite statt Startseite; Modell, Firmware und Integrationsversion berücksichtigen. Falls kein belastbarer Direktlink existiert, dies kennzeichnen und keine Links erfinden.
- [ ] Dreistufige Anleitung beibehalten: kurze Klickanleitung im Setup Assistant, ausführliches eigenes Handbuch, offizielle Dokumentation. Links aus dem Assistant zum passenden Handbuchabschnitt prüfen; neuer Tab. Deutsch und Englisch konsistent halten.
- [ ] Anschließend sämtliche anderen Installationsroutinen aus Sicht einer Neuinstallation prüfen: GitHub-Repositories, HACS, Home Assistant App Store, Integrationen, Abhängigkeiten, Reihenfolge, Erstinstallation, Migration und Updates. Fehlende, falsche, veraltete oder nicht öffentlich erreichbare Links identifizieren und korrigieren. Handbuch und tatsächlichen Code abgleichen.
- [ ] Bereits funktionierende Integrationen nicht unnötig erneut einrichten. Keine eigenen Modbus-Manager-Templates erstellen. PV-/Energieregelung unverändert lassen.
- [ ] Modell- und integrationsspezifische Einschränkungen dokumentieren (laut bisheriger Übergabe 13 Profile mit Vorbehalten; Anzahl verifizieren).
- [ ] Automatisierte Prüfungen und soweit möglich praktische HA-Neuinstallation und Update testen; nicht durchführbare Tests ausdrücklich kennzeichnen.
- [ ] Vor Freigabe Änderungen, Prüfergebnisse und verbleibende Risiken zusammenfassen. Merge und Veröffentlichung erst nach ausdrücklichem Auftrag.

## Zusammenarbeit über mehrere Chats

Vor Änderungen aktuellen Zweigstand lesen, vorhandene Änderungen erhalten, kleine nachvollziehbare Commits erstellen und diese Checkliste mit tatsächlichen Ergebnissen, Commit-Referenzen und Blockern aktualisieren. Bei paralleler Bearbeitung Konflikte prüfen; keine fremden Änderungen überschreiben. Offene Punkte nicht als erledigt markieren, bevor sie geprüft sind.

Die Herstellerlink-Recherche und die umfassende Installationsprüfung wurden zum Zeitpunkt dieser Übergabe noch nicht durchgeführt.
