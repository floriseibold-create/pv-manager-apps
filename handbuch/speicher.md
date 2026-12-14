<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Hausspeicher verstehen und optimieren

Speicherfenster, Laderegelung, Akku-Jojo und Wartung.

<div class="path">

Bedienpfad PV Manager → PV & Speicher

</div>

## Speicherkarte lesen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/03-speicher-f484bdd.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/03-speicher-f484bdd.webp" loading="lazy" width="708" height="596" alt="Hausspeicher mit nutzbarem und absolutem SoC" /></a>
Hausspeicher mit nutzbarem und absolutem SoC · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Der große SoC-Kreis zeigt im Beispiel 68 % nutzbar.
</div></li>
<li><span class="num">2</span>
<div>
Der absolute SoC liegt bei 71 %. Er kann wegen des effektiven Betriebsfensters abweichen.
</div></li>
<li><span class="num">3</span>
<div>
Die tatsächliche Leistung beträgt 2 kW.
</div></li>
<li><span class="num">4</span>
<div>
Der Planer-Sollwert von 3 kW ist keine gemessene Ladeleistung.
</div></li>
</ol>
</figure>

Bei einem Speicher mit relativem Herstellerwert muss die Software anhand des Profilfensters auf eine absolute Skala umrechnen. Beispiel: 50 % innerhalb 10–90 % entsprechen absolut 50 %. Bei einem effektiven Fenster von 20–90 % sind dies rund 43 % des nutzbaren Fensters. Ohne bekannte Grenzen kann die Umrechnung unbekannt sein.

## Laden und Reserven

Der Tagesplaner schätzt, wie viel Energie bis zum Ziel fehlt. Er reserviert bei der EV-Zuteilung Energie und Leistung für den Speicher. Bei guten PV-Tagen kann die Batterieladung vorübergehend zurückgehalten werden, um spätere Erzeugungsspitzen aufzunehmen. An schwachen Tagen bzw. nach der Pause wird die normale Freigabe wiederhergestellt, soweit die Hardware das erlaubt.

### Akku-Jojo – warum schwankt der SoC?

Eine grob gestufte Wallbox benötigt möglicherweise 4,1 kW, obwohl nur 3,8 kW freie PV verfügbar sind. Der Speicher kann die fehlenden 0,3 kW zeitweise bereitstellen. Sobald die konfigurierte Untergrenze erreicht ist, muss der Manager die Unterstützung reduzieren oder beenden. Erst bei erneuter Freigabe kann die Batterie wieder als Puffer dienen.

<div class="concept">

![](data:image/svg+xml;base64,PHN2ZyBhcmlhLWxhYmVsPSJTY2hlbWF0aXNjaGVyIEFra3UtSm9qby1WZXJsYXVmIHp3aXNjaGVuIFdpZWRlcmZyZWlnYWJlIHVuZCBVbnRlcmdyZW56ZSIgcm9sZT0iaW1nIiB2aWV3Ym94PSIwIDAgNjQwIDE5MCI+PHJlY3QgZmlsbD0iI2VlZjVmMiIgaGVpZ2h0PSIxNDIiIHJ4PSI4IiB3aWR0aD0iNTYwIiB4PSI1NSIgeT0iMTgiIC8+PHBhdGggZD0iTTU1IDQ1SDYxNSBNNTUgMTI2SDYxNSIgc3Ryb2tlPSIjNjI4MzdkIiBzdHJva2UtZGFzaGFycmF5PSI3IDUiIC8+PHRleHQgeD0iNjAiIHk9IjM5Ij45MCAlIFdpZWRlcmZyZWlnYWJlPC90ZXh0Pjx0ZXh0IHg9IjYwIiB5PSIxNDgiPjc1ICUgVW50ZXJncmVuemU8L3RleHQ+PHBhdGggZD0iTTYyIDEwNSBMMTU1IDQ1IEwyNjAgMTI2IEwzNTAgNDUgTDQ1MCAxMjYgTDU0MiA0NSBMNjA1IDkxIiBmaWxsPSJub25lIiBzdHJva2U9IiMwMDdlNzYiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLXdpZHRoPSI0IiAvPjx0ZXh0IHg9IjU2IiB5PSIxODEiPlplaXQg4oaSIChzY2hlbWF0aXNjaCwga2VpbmUgTWVzc2RhdGVuKTwvdGV4dD48L3N2Zz4=)

</div>

Die Code-Defaults dieser Version sind 75 % Untergrenze, 90 % Wiederfreigabe und 5 Prozentpunkte Abstand der oberen Optimierungszone. Die Parameter sind im [Index](parameter.md) erläutert. Sie sind keine universellen Empfehlungen für jede Batterie.

## Temperatur und manuelle Steuerung

Temperaturabhängige Grenzen benötigen einen korrekt gemappten Sensor und müssen ausdrücklich aktiviert werden. Verwende nur freigegebene Grenzwerte des Herstellers. Die Code-Hysterese beginnt standardmäßig bei 5 °C (kalt) bzw. 35 °C (heiß), mit Rückschwellen 10 °C bzw. 30 °C. Bei Zwangsladung/-entladung nach Ende die tatsächliche Rückkehr in die Automatik kontrollieren.

## Balancing durchführen

In 0.5.4.116 ist ein einzelner Volllade-/Haltevorgang vorgesehen. Die aktuellen Defaults: 14 Tage Intervall, 2 h Hold, 99 % Hold-Minimum, 100 W Hold-Leistung, 3 kW Prozessleistung, 0 zusätzliche Entladezyklen. Alte Mehrzyklusparameter existieren teilweise im Modell, sind aber kein Nachweis eines aktiven Mehrzyklusablaufs.

Vor Start Herstelleranforderungen, SoC, Leistung und Stellrollen prüfen. Beobachte Vorbereitung, Laden, Halten und Rückstellung. Falls der Ablauf gestört wird, muss die reale Wiederherstellung der normalen Gerätewerte bestätigt werden. 100 % Anzeige allein beweist kein erfolgreiches BMS-Balancing.

**Einheiten nicht verwechseln**

kW ist die momentane Leistung. kWh ist Energie. Ein Speicher mit 6 kWh, der mit 2 kW lädt, nimmt in drei Stunden rechnerisch 6 kWh auf – vor Verlusten und Ladebegrenzungen.

Technische Grundlage (Release 0.5.4.116)

\`battery_soc.py\`, \`battery_power_limits.py\`, \`balancing.py\`, \`coordinator.py\`, \`engine.py\`, \`const.py\`.

<div class="page-nav">

[← Sofortladen mit Powercharge](powercharge.md)[Tagesplanung und Lernen →](planung.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
