<div class="breadcrumb">

[Handbuch](README.md) / Installation

</div>

<div class="kicker">

Installation · Version 0.5.5.1

</div>

# Updates und Wiederherstellung

Das vollständige Release installieren und danach den laufenden Stand prüfen.

<div class="path">

Bedienpfad PV Setup → Expertenansicht → Updates / Wiederherstellung

</div>

## Vor einem Update

- Vollständiges Home-Assistant-Backup anlegen und bisheriges ZIP behalten.
- Laufende Zwangs- oder Ladeaufträge sicher beenden bzw. kontrollieren.
- Bei EOS die separate Konfiguration sichern.

## Paket aktualisieren

Aktualisiere zuerst den Setup Assistant über seine App-Seite. Öffne ihn anschließend und wähle **Integrationsdateien aktualisieren**. Die App prüft die SHA-256-Summe und die Manifestversion ihres eingebetteten Pakets. Programmordner und veröffentlichte Frontend-Dateien werden vor dem Austausch gesichert. Nach einem unterbrochenen Austausch öffne die App und starte die Installation erneut. Der Assistent stellt zuerst den gesicherten Stand wieder her. Nach Änderungen an einer aktiven Anlage steht das vollständige HA-Backup für die gemeinsame Wiederherstellung von Core-Konfiguration, Datenbank und App zur Verfügung.

## Von der lokalen App umziehen

Erstelle unter **Einstellungen → System → Backups** ein vollständiges Backup einschließlich der lokalen Setup-App und lade es herunter. Beende offene Einrichtungsvorgänge. Stoppe die lokale App und deaktiviere dort den automatischen Start. Installiere dann die App aus dem Repository. Die neue App verwendet den vorhandenen Anlagenentwurf unter der HA-Konfiguration. Vergleiche Geräte, Dashboard, historische Messwerte und Lernstände. Entferne die alte App erst nach erfolgreicher Prüfung. Bei einem Fehler stoppe die neue App. Nach einer Core-Migration stelle das zusammengehörige vollständige Backup wieder her.

## Erfolg kontrollieren

Nach Abschluss die laufende PV-Manager- und Setup-Version abgleichen. Prüfe unter Geräte & Dienste, ob die Integration geladen ist; kontrolliere Gerätezuordnungen und die wichtigsten Messwerte. Öffne Dashboard und Fahrzeugportal. Eine vorhandene neue Datei auf Disk allein beweist kein erfolgreiches Update.

## Wenn die Installation fehlschlägt

Migrations- bzw. Core-Fehler protokollieren und Diagnose sichern. Kein unkontrolliertes Downgrade über neuere Config-Entry-Daten versuchen. Gegebenenfalls zusammengehöriges Backup wiederherstellen. Ein normales Softwareupdate soll nicht ohne ausdrücklichen Auftrag das EOS-Modell umschreiben.

## Protokolle exportieren

In der Expertenansicht die Protokolle öffnen, den relevanten Zeitraum auswählen und das Diagnose-/Logpaket exportieren. Notiere Zeitpunkt, erwartetes Verhalten, tatsächlichen Zustand und die installierte Version. Sensible Informationen vor dem Weitergeben prüfen.

Technische Grundlage (Release 0.5.4.116)

\`pv_manager_setup/app/server.py\`, \`pv_manager_update_helper/\`, \`configuration_migration.py\`, \`README.md\`.

<div class="page-nav">

[← Meine Fahrzeuge](portal.md)[Fehler finden und beheben →](fehlerhilfe.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
