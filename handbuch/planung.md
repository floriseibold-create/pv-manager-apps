<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Tagesplanung und Lernen

Wie der PV Manager das verbleibende Energieangebot und den typischen Bedarf abschätzt.

<div class="path">

Bedienpfad PV Manager → Planung

</div>

## Das Tagesbudget

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/04-tagesplan-lernen-61536ca.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/04-tagesplan-lernen-61536ca.webp" loading="lazy" width="780" height="960" alt="Tagesplan mit Energieaufteilung" /></a>
Tagesplan mit Energieaufteilung · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Verbleibende PV und erwarteter Hausbedarf.
</div></li>
<li><span class="num">2</span>
<div>
Pflichtbedarf wird getrennt von frei verteilbarer Energie dargestellt.
</div></li>
<li><span class="num">3</span>
<div>
Zuteilungen für Ressourcen sind Energiemengen, keine sofortigen Leistungsbefehle.
</div></li>
</ol>
</figure>

Beispiel: 21,1 kWh Rest-PV minus 5,2 kWh erwarteter Hausbedarf minus 1,5 kWh Prognosereserve ergeben 14,4 kWh vor weiteren Grenzen. Die Verteilung hängt von Bedarf, Prioritäten und verfügbarer Aufnahmeleistung ab. Eine erwartete Solarstunde nach der Abfahrt hilft nicht dabei, die Abfahrt rechtzeitig zu erreichen.

## Lernen & Prognose

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/04-tagesplan-lernen-3913ca4.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/04-tagesplan-lernen-3913ca4.webp" loading="lazy" width="780" height="1368" alt="Lernkarte" /></a>
Lernkarte · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

Die operative Fahrzeuglernung wertet geeignete Fahrten, Abfahrts-/Rückkehrzeiten, Wochentage und Verbrauch aus. Haus- und Wärmepumpenlernung nutzen abgeschlossene Tage und geeignete Messwerte. Es handelt sich nicht um generative KI, sondern um statistische bzw. gewichtete Prognosen mit Fallbacks.

Die Karte **Lernen & Prognose** zeigt zusätzlich ein beobachtendes Musterlernverfahren (Shadow). Diese zusätzliche Ansicht ist nicht gleichbedeutend mit dem aktiven Fahrzeugplaner. Eine angezeigte Winterprognose ist kein direkter Aktorbefehl. Urlaub wird nicht als normales Nutzungsverhalten gelernt.

## Was tun, wenn das Ergebnis nicht passt?

Prüfe, ob genug geeignete Historie vorhanden ist, ob der richtige Wochentag und das richtige Fahrzeug gewählt sind und ob ein einmaliger Termin Vorrang hat. Bei einem festen Bedarf einen Termin explizit im Kalender anlegen. Nicht aus einer einzigen ungewöhnlichen Fahrt das gesamte Nutzungsprofil ändern.

Technische Grundlage (Release 0.5.4.116)

\`energy_planner.py\`, \`adaptive_learning.py\`, \`vehicle_learning.py\`, \`mobility_learning.py\`, \`dashboard.py\`.

<div class="page-nav">

[← Hausspeicher verstehen und optimieren](speicher.md)[Sondermodi und Winterbetrieb →](modi.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
