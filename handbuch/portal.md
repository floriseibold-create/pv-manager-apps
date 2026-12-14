<div class="breadcrumb">

[Handbuch](README.md) / Erweiterungen

</div>

<div class="kicker">

Erweiterungen · Version 0.5.5.1

</div>

# Meine Fahrzeuge

Ein eigener Zugang zur Fahrzeugplanung und Energieübersicht.

## Was sieht ein Fahrzeugnutzer?

Das Fahrzeugportal bietet eine persönliche Sicht auf freigegebene Fahrzeuge. Es trennt die persönliche Ladeplanung von der Anlagenadministration. Der Kalender und die Ladeziele werden mit dem Hauptdashboard geteilt.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/11-fahrzeugportal-c428594.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/11-fahrzeugportal-c428594.webp" loading="lazy" width="748" height="1700" alt="Fahrzeugportal auf einem Smartphone" /></a>
Fahrzeugportal auf einem Smartphone · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

## Zugänge verwalten

Als Administrator die Benutzer und Fahrzeuge im Portal-Adminbereich zuordnen. Danach mit dem jeweiligen Benutzerkonto prüfen, ob ausschließlich die vorgesehenen Fahrzeuge und Funktionen sichtbar sind. Die Darstellung eines eigenen Fahrzeugs ist kein Nachweis für eine vollständige Rechteprüfung.

## Planung und Laden

Der Nutzer kann je nach Freigabe Abfahrten setzen und Powercharge bedienen. Die gemeinsame Oberfläche folgt den Fahrzeugfunktionen im [Abfahrtskalender](abfahrt.md). Nach einem gespeicherten Termin wird er auch im Hauptdashboard sichtbar.

## Abrechnung

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/11-fahrzeugportal-18880d9.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/11-fahrzeugportal-18880d9.webp" loading="lazy" width="748" height="1620" alt="Weitere Bereiche des Fahrzeugportals" /></a>
Weitere Bereiche des Fahrzeugportals · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

PV-, Netz-, Batterie- und nicht zugeordnete Energie werden getrennt erfasst. Kosten hängen von den hinterlegten Tarifen und verlässlicher Quellzuordnung ab. Für nicht zugeordnete Energie kann ein Preis fehlen. Die Anzeige allein ist kein Nachweis für eichrechtskonforme Abrechnung.

Technische Grundlage (Release 0.5.4.116)

\`vehicle_portal.py\`, \`portal_access.py\`, \`portal_schedule.py\`, \`portal_billing\*.py\`, \`frontend/pv-manager-portal.js\`.

<div class="page-nav">

[← Wärmepumpen und flexible Verbraucher](waerme.md)[Updates und Wiederherstellung →](wartung.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
