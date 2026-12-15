# evcc-Katalogabgleich

Vollständige Dateiliste der drei evcc-Template-Verzeichnisse (Git-Tree `9404d825d6a659d8ce7f47d3b0d2e14ac04506e0`, nicht abgeschnitten). Abgleich mit den im PV-Manager-Setup-Payload 0.5.5.1 enthaltenen Profil-IDs. Ein Treffer ist ein Profilvorschlag, kein Nachweis funktionierender Hardware oder automatisch installierbarer Integration.

| Kategorie | Dateien | Mit mindestens einem vorauswählbaren Rollenprofil | Nur manuell prüfbare Kandidaten | Ohne geprüften Alias |
|---|---:|---:|---:|---:|
| charger | 203 | 9 | 75 | 119 |
| meter | 248 | 44 | 38 | 166 |
| vehicle | 68 | 27 | 27 | 14 |

123 vorhandene PV-Manager-Profile, 308 profilbezogene Alias-Einträge einschließlich dokumentierter/kompatibler Altnamen. OCPP-Einträge werden nur zur manuellen Prüfung angeboten. Zähler mit Nutzung grid erzeugen weiterhin keinen zusätzlichen Wechselrichter. Mehrdeutige Modellfamilien und unterschiedliche Transportwege sind prüfpflichtig; fehlende Aliasse werden nicht geraten.

Die vollständige [Abdeckungsliste](evcc-coverage.csv) umfasst auch nicht zugeordnete Templates. Sie bezieht sich auf Dateinamen; einzelne kanonische Template-IDs können davon abweichen. Der XML-Katalog enthält dafür explizite Altnamen, soweit geprüft. Nicht zugeordnet bedeutet nicht zwingend technisch inkompatibel. Die maschinenlesbare Quelle ist [evcc Git-Tree](https://api.github.com/repos/evcc-io/evcc/git/trees/9404d825d6a659d8ce7f47d3b0d2e14ac04506e0?recursive=1).
