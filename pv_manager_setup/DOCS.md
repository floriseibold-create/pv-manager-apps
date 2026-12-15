# PV Manager Setup Assistant 0.5.6.1

Neu: [Bestehende evcc-Anlage importieren](IMPORT.md). Die Gerätezuordnung stammt aus XML-Profilerweiterungen; [evcc-Katalogabgleich](IMPORT_CATALOG.md). Der Import ist eine Vorabfunktion für die Ersteinrichtung; er aktiviert keine Regelung. Das eingebettete Integrationspaket bleibt auf 0.5.5.1.

Seit 0.5.5.2 ist die direkte Installation von Huawei Solar korrigiert. Der eingebettete PV Manager bleibt auf 0.5.5.1; bestehende Anlagen benötigen deswegen kein Integrationsupdate. Bei Erstinstallation wird weiterhin das verifizierte Paket 0.5.5.1 installiert.

1. [Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ffloriseibold-create%2Fpv-manager-apps). Bestätige die angezeigte Adresse. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die GitHub-Adresse hinzufügen.
2. [PV Manager Setup Assistant öffnen](https://my.home-assistant.io/redirect/supervisor_app/?app=6ffcf73f_pv_manager_setup), **Installieren**, dann **Starten** und **Weboberfläche öffnen** wählen. Optional **In Seitenleiste anzeigen** aktivieren.
3. Der Assistent liest die vorhandenen Geräte. Wähle die Geräte deiner Anlage aus und prüfe die Zuordnungen. Fehlende Integrationen bereitest du auf der Seite **Anbindung prüfen** vor. Anbieter-Anmeldungen erfolgen im Dialog des Anbieters. HACS wird nur für ausgewählte Community-Integrationen benötigt. EOS kannst du überspringen.
4. Bestätige den Plan. Bei Bedarf prüft der Assistent die Core-Konfiguration und startet Home Assistant nach deiner Bestätigung neu. Öffne den gespeicherten Plan erneut, falls du das Fenster geschlossen hast.
5. Wähle **PV Manager in HA hinzufügen**. Prüfe danach über **Dashboard öffnen** die zugeordneten Messwerte. Für zusätzliche Geräte öffnest du den Assistenten erneut.


## Update und Wiederherstellung

Aktualisiere zuerst den Setup Assistant über seine App-Seite. Öffne ihn anschließend und wähle **Integrationsdateien aktualisieren**. Die App prüft die SHA-256-Summe und die Manifestversion ihres eingebetteten Pakets. Programmordner und veröffentlichte Frontend-Dateien werden vor dem Austausch gesichert. Nach einem unterbrochenen Austausch öffne die App und starte die Installation erneut. Der Assistent stellt zuerst den gesicherten Stand wieder her. Nach Änderungen an einer aktiven Anlage steht das vollständige HA-Backup für die gemeinsame Wiederherstellung von Core-Konfiguration, Datenbank und App zur Verfügung.

Erstelle unter **Einstellungen → System → Backups** ein vollständiges Backup einschließlich der lokalen Setup-App und lade es herunter. Beende offene Einrichtungsvorgänge. Stoppe die lokale App und deaktiviere dort den automatischen Start. Installiere dann die App aus dem Repository. Die neue App verwendet den vorhandenen Anlagenentwurf unter der HA-Konfiguration. Vergleiche Geräte, Dashboard, historische Messwerte und Lernstände. Entferne die alte App erst nach erfolgreicher Prüfung. Bei einem Fehler stoppe die neue App. Nach einer Core-Migration stelle das zusammengehörige vollständige Backup wieder her.

## English quickstart

1. [Add the repository](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ffloriseibold-create%2Fpv-manager-apps) in Home Assistant, then [open the app](https://my.home-assistant.io/redirect/supervisor_app/?app=6ffcf73f_pv_manager_setup).
2. Select **Install**, **Start** and **Open web UI**. You can enable the sidebar entry.
3. Select detected devices or add their profiles. Review entity assignments and approve the integrations you need. Skip HACS and EOS if your devices do not require them.
4. Confirm the plan. Approve a Core restart if prompted. Return to the assistant and confirm **Add PV Manager to HA**.
5. Select **Open dashboard** after Home Assistant registers it.

The Supervisor needs read access to a private Git repository. Before migrating, create and download a full HA backup, stop the local app and disable its automatic start. Update the repository app through its store page and then install its matching integration from the assistant. Restore the complete backup if a Core migration must be reversed.
