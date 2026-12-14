<div class="breadcrumb">

[Handbuch](README.md) / Referenz

</div>

<div class="kicker">

Referenz · Version 0.5.5.1

</div>

# Dokumentationsstand und Quellen

Nachvollziehbarkeit und Grenzen dieses Handbuchs.

## Softwarebasis

Das verwendete Archiv ist `ha_pv_manager_v0.5.4.116_complete_eos_native_multidevice(1).zip`. Das Integrationsmanifest weist Version **0.5.4.116** aus. Einige historische README-Überschriften im Paket tragen ältere Versionsnummern; sie wurden nicht als aktuelle Versionsidentifikation benutzt.

Die deutschsprachigen Bedienkapitel wurden anhand der ausgelieferten Python-, HTML-, JS- und Übersetzungsdateien neu als aufgabenorientierte Anleitung aufgebaut. Der ausführliche Parameterindex, der Profilkatalog und der technische Anhang übernehmen die vorangegangene Codeauswertung; sie sind weiterhin fachliche Prüfentwürfe.

## Bildquellen und Renderverfahren

Die Ansichten werden aus dem Original-Frontend und dem Original-Setup-HTML in Chromium mit 390 CSS-Pixeln und Gerätefaktor 2 erzeugt. HA-Host, Icons und API-Antworten sind teilweise simuliert; die Zahlen sind Beispiele. Für die neu erzeugten Dialogbilder wurden die originalen UI-Funktionen verwendet. Nummern und Ausschnitte sind redaktionelle Markierungen, keine Bestandteile der Software. Der Bildlink öffnet den Ausschnitt in Originalgröße.

Die vollständigen Rendering-Skripte sowie die Protokolle befinden sich im Paket. Nicht alle Geräte- und Fehlerdialoge sind gerendert. Insbesondere fehlen reale HA-OptionsFlow- und physische Fehlerzustände. Die EOS-Ansicht wurde mit einer simulierten Antwort dargestellt. In den original gerenderten mobilen Abfahrtsdialogen überlappen sich native Datums-/Zeitfelder teilweise; Chromium zeigt dort ein abweichendes Datums-/Zeitformat. Diese UI-Einschränkung wurde nicht retuschiert.

## Vorbilder für den Aufbau

Die folgenden Dokumentationen dienten als strukturelle Vorbilder, nicht als Quelle für PV-Manager-Funktionen:

- [evcc – Ladefunktionen](https://docs.evcc.io/en/features/modes/): nach Ladeaufgaben getrennte Erklärungen.
- [Victron VRM – Dashboard](https://www.victronenergy.com/media/pg/VRM_Portal_manual/de/dashboard.html): bebilderte Erläuterung der Oberfläche und Werte.
- [Home Assistant – Erste Schritte](https://www.home-assistant.io/getting-started): Einführung, Einrichtung, Bedienung und Fehlerhilfe trennen.
- [Diátaxis](https://www.diataxis.fr/): Tutorials, How-to, Erklärung und technische Referenz unterscheiden.

## Offene Abnahme

- Reale HA-Bedienung sowie tatsächlicher Start/Stopp, Speichersteuerung und Phasenwechsel sind nicht getestet.
- EOS-Mehrgeräteplanung und native thermische Modellierung benötigen eine reale Server- und Hardwareprüfung.
- Bekannter Winter/Netzpreis-Regressionsfehler aus dem Releasebericht bleibt offen; die Softwaretests wurden für dieses Handbuch nicht vollständig erneut ausgeführt.
- Parameterwirkungen und geräteabhängige Wertebereiche müssen fachlich freigegeben werden.
- Englisch folgt nach der deutschen Freigabe.

Software und Regelung wurden nicht geändert. Dieses Paket enthält ausschließlich die Dokumentationswebsite und zugehörige Quellen-/Renderhilfen.

[Ausführlicher früherer Prüfbericht](pruefbericht.md).

<div class="page-nav">

[← Entwicklerhandbuch](entwicklung.md)[Technischer Prüfbericht →](pruefbericht.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
