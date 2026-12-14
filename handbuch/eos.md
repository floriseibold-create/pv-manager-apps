<div class="breadcrumb">

[Handbuch](README.md) / Erweiterungen

</div>

<div class="kicker">

Erweiterungen · Version 0.5.5.1

</div>

# Akkudoktor EOS anbinden

Externe Optimierung sicher in drei Stufen einführen.

<div class="path">

Bedienpfad PV Setup → Expertenansicht → EOS; PV Manager → Tagesplan → Akkudoktor EOS · Planer

</div>

## 1. Verstehen, was EOS übernimmt

EOS ist ein getrenntes Optimierungsprojekt. Seit 0.5.4.105 wird das Originalprojekt verwendet. PV Manager bleibt für die lokale Ausführung und Sicherheitsprüfung zuständig. Version 116 unterstützt sowohl den kompatiblen GENETIC-Pfad als auch die native OHMRAKEL42-Mehrgeräte-Run-API, sofern der Server sie anbietet.

<div class="flow">

<div>

PV · Last · Tarife · Gerätezustände

</div>

↓

<div>

EOS: strategischer Fahrplan

</div>

↓

<div>

PV Manager: Validierung, lokale Grenzen und Freigabe

</div>

↓

<div>

Wallbox · Speicher · freigegebene Verbraucher

</div>

</div>

## 2. EOS vorbereiten

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/18-eos-konfiguration-de9e079.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/18-eos-konfiguration-de9e079.webp" loading="lazy" width="704" height="1488" alt="EOS-Konfiguration im Setup Assistant" /></a>
EOS-Konfiguration im Setup Assistant · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Über die Register zwischen aktuellem EOS-Stand, PV Setup und Entwurf wechseln.
</div></li>
<li><span class="num">2</span>
<div>
Den aktuellen EOS-Stand in den Entwurf laden.
</div></li>
<li><span class="num">3</span>
<div>
Hier wird die Qualität der Solcast-Übergabe angezeigt.
</div></li>
<li><span class="num">4</span>
<div>
Vorlage speichern oder nach Prüfung bewusst nach EOS schreiben.
</div></li>
</ol>
</figure>

1.  EOS separat installieren bzw. vorhandenes Original-EOS starten. Eine bestehende Konfiguration sichern.
2.  In PV Setup die Expertenansicht öffnen und den EOS-Konfigurationsdialog verwenden. Aktuelle EOS-Konfiguration, gespeicherte Vorlage und Kandidaten aus PV Setup unterscheiden.
3.  Prüfe stabile Geräte-IDs, Speicherkapazitäten, Wirkungsgrade, Leistungsgrenzen und Tarife. Ein stationärer Speicher gehört genau zu dem physisch verbundenen Wechselrichter. Mehrere EVs getrennt modellieren.
4.  Entwurf validieren; optional eine Vorlage speichern. Erst nach fachlicher Prüfung bewusst in EOS schreiben. Das Schreiben kann bestehende Collections verändern.
5.  Messbindings und Solcast-Zeitreihe zurücklesen. Parallel aktive HA-Direktsteuerung durch EOS vermeiden.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/19-eos-entwurf.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/19-eos-entwurf.webp" loading="lazy" width="704" height="1488" alt="Bearbeitbarer EOS-Entwurf" /></a>
Bearbeitbarer EOS-Entwurf · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

## 3. Zuerst Shadow, dann Active

<div class="tablewrap">

| Modus  | Wirkung                                                                              |
|--------|--------------------------------------------------------------------------------------|
| off    | Lokaler Betrieb ohne EOS-Plan als Stellgrundlage                                     |
| shadow | Vergleichsplanung; keine Aktorausgabe aus EOS-Empfehlungen                           |
| active | Geprüfte Empfehlungen für freigegebene Ressourcen können lokal berücksichtigt werden |

</div>

Öffne den EOS-Planer im Tagesplan. Aktiviere die Bridge und wähle die benötigten Ressourcen. Standard ist `off`. Wechsle zuerst auf `shadow`, aktualisiere den Fahrplan und prüfe Vergleich, Status, IDs und Zeitreihen. Erst wenn die Empfehlungen nachvollziehbar und die Geräte abgenommen sind, `active` wählen.

## 4. Rückfall bei Problemen

Wenn ein Plan fehlt, zu alt, ungültig oder nicht ausführbar ist, darf er keine ungeprüften Aktorbefehle erzeugen. Prüfe die Serveradresse, Health, freigegebenen Ressourcen, Vorhersage und Modellzuordnung. Wechsle bei Auffälligkeiten auf Shadow oder Off. Der lokale Regler bleibt zuständig.

## Mehrgeräteplanung und Wärme

Native Modelle benötigen eindeutige Ressourcen-IDs. Ein einzelner EV-Plan darf nicht auf mehrere Fahrzeuge kopiert werden. Wärmepumpen erfordern ein reales EOS-Wärmemodell mit Wärmequelle, Kennfeld/COP, Zone und Messdaten. Version 116 kann unter Voraussetzungen lokale optionale Vorwärmung höher priorisieren, aber keine vollständige direkte native Raumtemperaturregelung ausführen.

**Bildabdeckung**

Die EOS-Dialoge wurden mit simulierten API-Antworten gerendert. Sie belegen keinen realen Server-Readback und keine erfolgreiche Übernahme. Das Flussdiagramm ist eine separate schematische Funktionsübersicht.

Technische Grundlage (Release 0.5.4.116)

\`eos_native.py\`, \`eos_bridge.py\`, \`eos_official.py\`, \`strategic_live.py\`, \`eos_forecast.py\`, \`pv_manager_setup/app/server.py\`, Releasebericht 0.5.4.116.

<div class="page-nav">

[← Sondermodi und Winterbetrieb](modi.md)[Wärmepumpen und flexible Verbraucher →](waerme.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
