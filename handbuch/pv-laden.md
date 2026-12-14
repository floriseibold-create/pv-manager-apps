<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Auto mit PV-Überschuss laden

Automatische Fahrzeugladung starten und laufende Sitzungen verstehen.

<div class="path">

Bedienpfad PV Manager → Wallboxen & EV

</div>

## 1. Fahrzeug verbinden

Stecke das Auto ein und prüfe die Wallbox-Sitzung. Ein bekannter Fahrzeugname steht für eine zugeordnete Sitzung. Ohne bestätigte Identität kann das Fahrzeug als Gast geladen werden, sofern Gastladen erlaubt ist. Fahrzeug-API und physische Wallbox sind getrennte Quellen.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/02-wallbox-ev-8745521.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/02-wallbox-ev-8745521.webp" loading="lazy" width="748" height="860" alt="Wallbox, Fahrzeug und aktuelle Ladeleistung" /></a>
Wallbox, Fahrzeug und aktuelle Ladeleistung · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Hier stehen der Wallboxzustand, die gemessene Leistung und der Strom.
</div></li>
<li><span class="num">2</span>
<div>
Das zugeordnete Fahrzeug wird namentlich angezeigt.
</div></li>
<li><span class="num">3</span>
<div>
Umschalten zwischen Ladeleistung und SoC.
</div></li>
<li><span class="num">4</span>
<div>
Der Balken zeigt aktuelle Leistung und die Markierungen für Mindest-, Soll- und Maximalleistung.
</div></li>
</ol>
</figure>

## 2. Fahrzeugautomatik aktivieren

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/02-wallbox-ev-242c7b0.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/02-wallbox-ev-242c7b0.webp" loading="lazy" width="748" height="896" alt="Fahrzeugautomatik und weitere Lademodi" /></a>
Fahrzeugautomatik und weitere Lademodi · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Mit <strong>Abfahrten einstellen</strong> öffnest du den Kalender.
</div></li>
<li><span class="num">2</span>
<div>
<strong>Fahrzeugautomatik</strong> regelt Start und Leistung.
</div></li>
<li><span class="num">3</span>
<div>
Powercharge ist ein separater Override. Im Beispiel fehlt absichtlich der Sollwert, weshalb das Panel nicht vollständig bedienbar ist.
</div></li>
<li><span class="num">4</span>
<div>
Unter Fahrzeugstatus findest du Details und weitere Ladefunktionen.
</div></li>
</ol>
</figure>

Im normalen Betrieb wählt der Manager die zulässige Ladestufe aus dem Energieangebot. Hausverbrauch, Batteriereserve, Fahrzeugbedarf und lokale Begrenzungen werden berücksichtigt. Bei zu wenig Leistung wartet der Manager oder reduziert den Ladestrom.

## 3. Ziele für den Alltag setzen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/12-ev-soc-158f2ca.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/12-ev-soc-158f2ca.webp" loading="lazy" width="748" height="490" alt="SoC-Ansicht derselben Session" /></a>
SoC-Ansicht derselben Session · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
SoC: gemeldeter oder geschätzter aktueller Ladezustand.
</div></li>
<li><span class="num">2</span>
<div>
Die blaue Markierung bezeichnet das Alltagsziel.
</div></li>
<li><span class="num">3</span>
<div>
Gelb zeigt das PV-Maximum, also die obere Grenze für optionalen Überschuss.
</div></li>
<li><span class="num">4</span>
<div>
Die beiden Werte können bei passenden Stellrollen verändert werden.
</div></li>
</ol>
</figure>

Beispiel: Das Auto hat 61 %, das Alltagsziel beträgt 70 % und das PV-Maximum 95 %. Bis zum Ziel fehlt Energie für den Alltag; bei weiterem Solarüberschuss kann optional bis zum PV-Maximum geladen werden. Das Fahrzeug-Ladelimit und die Hardwaregrenzen bleiben wirksam.

## Weshalb wartet das Fahrzeug trotz Sonne?

Bei 230 V und 6 A benötigt ein einphasiges Fahrzeug rund 1,38 kW, ein dreiphasiges rund 4,14 kW. Eine Wallbox mit groben Stufen kann daher nicht jede verfügbare Leistung aufnehmen. Akku-Jojo kann unter bestimmten Bedingungen den Abstand zur nächsten Stufe überbrücken. Siehe [Speicher](speicher.md).

**Normaler Zustand**

Eine Ladepause bei einer Wolke ist nicht automatisch ein Fehler. Prüfe den angezeigten Grund, bevor du Powercharge einschaltest.

## Gastfahrzeug laden

Bei unbekannter Identität steuert der PV Manager über die Wallbox. Ein fehlender SoC ist unbekannt, nicht 0 %. Wenn die Karte **Session zuordnen** anbietet, wähle nur das wirklich angeschlossene Fahrzeug. Kein bereits einer anderen aktiven Sitzung zugeordnetes Fahrzeug verwenden.

[Abfahrt einstellen](abfahrt.md) · [Sofort laden](powercharge.md) · [Auto lädt nicht](fehlerhilfe.md#auto-laedt-nicht)

Technische Grundlage (Release 0.5.4.116)

\`ev_session.py\`, \`ev_execution.py\`, \`wallbox_adapter.py\`, \`engine.py\`, \`vehicle_learning.py\`, \`frontend/pv-manager-cards.js\`, \`frontend/pv-manager-ui-kit.js\`.

<div class="page-nav">

[← Dashboard und Energiefluss](dashboard.md)[Auto bis zur Abfahrt laden →](abfahrt.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
