<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Dashboard und Energiefluss

Welche Zahlen sind Messwerte, welche sind Sollwerte – und warum lädt die Anlage gerade so?

<div class="path">

Bedienpfad PV Manager → Start

</div>

## Status und Ladefenster

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/01-start-489fc75.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/01-start-489fc75.webp" loading="lazy" width="780" height="800" alt="Status des Managers" /></a>
Status des Managers · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Hauptschalter: Automatikbetrieb des Managers ein/aus.
</div></li>
<li><span class="num">2</span>
<div>
Tagesklasse: Einschätzung des solaren Energieangebots.
</div></li>
<li><span class="num">3</span>
<div>
Ladefenster: Prognosebasierte erwartete Ladezeiten, sofern Zeitreihen verfügbar sind.
</div></li>
</ol>
</figure>

## Die fünf Energieflüsse lesen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/01-start-067669f.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/01-start-067669f.webp" loading="lazy" width="780" height="1530" alt="Energiefluss der Beispielanlage" /></a>
Energiefluss der Beispielanlage · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
PV liefert <strong>6,2 kW</strong>. Das ist die aktuelle Leistung, nicht der Tagesertrag.
</div></li>
<li><span class="num">2</span>
<div>
Netz −500 W bedeutet in der dargestellten Vorzeichenkonvention Einspeisung.
</div></li>
<li><span class="num">3</span>
<div>
Hauslast ohne EV: 900 W.
</div></li>
<li><span class="num">4</span>
<div>
Speicher lädt mit 2 kW und hat 68 % SoC.
</div></li>
<li><span class="num">5</span>
<div>
Das Auto nimmt 2,8 kW auf; 61 % ist sein gemeldeter Ladezustand.
</div></li>
</ol>
</figure>

### Rechenbeispiel

<div class="balance">

<div>

PV-Erzeugung**6,2 kW**

</div>

<div class="bars">

</div>

<div class="key">

Haus 0,9Auto 2,8Speicher 2,0Netz 0,5

</div>

</div>

Die Erzeugung verteilt sich in diesem Beispiel vollständig. In realen Anlagen können Messstellen auf AC- und DC-Seite, Zeitversatz und nicht erfasste Verbraucher einen Bilanzrest erzeugen.

## Warum regelt der Manager so?

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/01-start-9fdbee8.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/01-start-9fdbee8.webp" loading="lazy" width="780" height="784" alt="Was passiert gerade?" /></a>
Was passiert gerade? · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Die Klartextzeile erläutert den aktuellen Zustand der Batterie.
</div></li>
<li><span class="num">2</span>
<div>
Der Ladevorgang folgt im Beispiel dem PV-Überschuss.
</div></li>
<li><span class="num">3</span>
<div>
Die vorgesehene Ladeleistung ist ein Soll bzw. eine Freigabe.
</div></li>
<li><span class="num">4</span>
<div>
Fehlende Prognosewerte werden explizit angezeigt.
</div></li>
</ol>
</figure>

Ein hoher Sollwert garantiert keinen gleich hohen Stromfluss. Wenn die Leistung kleiner als erwartet ist, prüfe die [Fahrzeugstatuskarte](pv-laden.md) oder [Speicherkarte](speicher.md).

## Wo finde ich welche Funktion?

<div class="tablewrap">

| Bereich                      | Zweck                                              |
|------------------------------|----------------------------------------------------|
| Start                        | Energiefluss, Status und kurze Erklärungen         |
| Wallboxen & EV               | Sitzung, Fahrzeugautomatik, Abfahrten, Powercharge |
| PV & Speicher                | Speicherzustand und PV-Geräte                      |
| Planung                      | Tagesbudget, Lernen, EOS                           |
| Einstellungen                | Betrieb, Mobilität, gerätespezifische Parameter    |
| Diagnose / Wartung & Abnahme | Messqualität, Fehler, Rückmeldungen und Prüfungen  |

</div>

Die Navigation und Karten hängen von den eingerichteten Geräten ab. Bei aktivem Dashboard-Auto-Update sollte eine individuelle Zusatzansicht separat angelegt werden.

Technische Grundlage (Release 0.5.4.116)

\`dashboard.py\`, \`dashboard_status.py\`, \`frontend/pv-manager-cards.js\`, \`energy_balance.py\`.

<div class="page-nav">

[← Anlage in Betrieb nehmen](inbetriebnahme.md)[Auto mit PV-Überschuss laden →](pv-laden.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
