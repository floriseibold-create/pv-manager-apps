<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Sofortladen mit Powercharge

Unabhängig vom aktuellen Solarüberschuss bewusst schneller laden.

<div class="path">

Bedienpfad Wallboxen & EV → Ladeplanung → Powercharge

</div>

## Wann ist Powercharge sinnvoll?

Powercharge ist für Situationen gedacht, in denen das Fahrzeug jetzt Energie benötigt. Anders als bei der normalen PV-Automatik kann Netzbezug entstehen. Die elektrische und lokale Leistungsfreigabe wird dadurch nicht aufgehoben.

## Leistung wählen und starten

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/15-powercharge-dd36ba1.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/15-powercharge-dd36ba1.webp" loading="lazy" width="748" height="930" alt="Powercharge ist eingeschaltet" /></a>
Powercharge ist eingeschaltet · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Der Schalter ist blau: Powercharge ist aktiv.
</div></li>
<li><span class="num">2</span>
<div>
Der Schieberegler wählt eine angebotene Leistungsstufe.
</div></li>
<li><span class="num">3</span>
<div>
Die gewählte Leistung und der feste Phasenmodus stehen unter dem Regler.
</div></li>
<li><span class="num">4</span>
<div>
Während Powercharge wird die normale Fahrzeugautomatik übersteuert.
</div></li>
</ol>
</figure>

Je nach Sitzung und verfügbarer Steuerung bietet die Oberfläche einen Leistungs-Sollwert oder – im Fahrzeugportal bei geeignetem SoC – ein SoC-Ziel an.

1.  Prüfe, dass die richtige Wallbox und das richtige Fahrzeug angezeigt werden.
2.  Schalte **Powercharge** ein und wähle die angebotene zulässige Leistung bzw. das Ziel in der entsprechenden Ansicht. Im Hauptdashboard ist die Leistungsauswahl im ausgeschalteten Zustand gesperrt.
3.  Beobachte die tatsächliche Ladeleistung. Graue Stufen oder Sperrzeiten bei Phasenwechsel nicht umgehen.
4.  Schalte Powercharge nach dem Bedarf wieder aus oder prüfe das Ende bei einem SoC-basierten Ziel. Kontrolliere, dass die normale Automatik wieder sinnvoll regelt.

**Netzbezug möglich**

Powercharge ist bewusst keine reine Überschussladung. Die maximalen Geräte-, Gruppen- und Standortgrenzen gelten weiterhin.

## Manuell starten und stoppen

Unter **Fahrzeugstatus → Weitere Ladefunktionen** können abhängig von den verfügbaren Entitäten Start und Stop angeboten werden. Ein manueller Start ist nicht identisch mit dauerhaftem Powercharge. Ein Stopp muss durch gemessenen Stromfluss bzw. den bestätigten Gerätezustand nachvollziehbar sein.

Ist ein Stopp unbestätigt, prüfe zuerst das Gerät und stelle nötigenfalls unabhängig vom Manager einen sicheren Zustand her. [Fehlerhilfe](fehlerhilfe.md#stopp-nicht-bestaetigt).

Technische Grundlage (Release 0.5.4.116)

\`frontend/pv-manager-cards.js\` (Powercharge-Leistungsauswahl), \`frontend/pv-manager-portal.js\`, \`vehicle_portal.py\`, \`ev_execution.py\`, \`output_safety.py\`.

<div class="page-nav">

[← Auto bis zur Abfahrt laden](abfahrt.md)[Hausspeicher verstehen und optimieren →](speicher.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
