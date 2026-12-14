<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Auto bis zur Abfahrt laden

Einmalige Termine, regelmäßige Fahrten und Ziel-SoC richtig einstellen.

<div class="path">

Bedienpfad Wallboxen & EV → Ladeplanung → Geplante Abfahrten → Abfahrten einstellen

</div>

## Einmalige Abfahrt anlegen

Du willst morgen um 06:55 Uhr mit 70 % losfahren? Verwende einen einmaligen Termin. Der reguläre Wochenplan bleibt bestehen.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/13-abfahrt-1e072aa.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/13-abfahrt-1e072aa.webp" loading="lazy" width="712" height="944" alt="Dialog „Einmalige Abfahrt“" /></a>
Dialog „Einmalige Abfahrt“ · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Wechsle bei Bedarf zwischen einmaliger Abfahrt und Wochenplan.
</div></li>
<li><span class="num">2</span>
<div>
Wähle den gewünschten Tag.
</div></li>
<li><span class="num">3</span>
<div>
Datum, Uhrzeit und Ziel-SoC kontrollieren.
</div></li>
<li><span class="num">4</span>
<div>
Mit <strong>Einmalige Abfahrt übernehmen</strong> speichern. Die Übersicht zeigt anschließend den geplanten Termin.
</div></li>
</ol>
</figure>

1.  Tippe auf **Abfahrten einstellen**.
2.  Wähle **Einmalige Abfahrt** und den Tag, z. B. morgen.
3.  Trage Uhrzeit und Ziel-SoC ein.
4.  Übernimm den Termin. Prüfe anschließend die nächste Abfahrt auf der Fahrzeugkarte.

Zum Entfernen denselben Tag öffnen und **Einmalige Abfahrt löschen** wählen. Das reguläre Ziel wird dann für das Datum wieder sichtbar. Ein expliziter Einmaltermin hat Vorrang, auch wenn er unter dem regulären Mindestziel liegt.

## Regelmäßigen Wochenplan einrichten

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/14-wochenplan-bb42430.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/14-wochenplan-bb42430.webp" loading="lazy" width="712" height="1136" alt="Dialog „Wochenplan“" /></a>
Dialog „Wochenplan“ · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Regelmäßige Wochenplanung aktivieren.
</div></li>
<li><span class="num">2</span>
<div>
Name, Abfahrt, Rückkehr und optionalen Ziel-SoC eintragen.
</div></li>
<li><span class="num">3</span>
<div>
Wochentage zuweisen. Ein Tag darf nicht gleichzeitig zwei Profilen angehören.
</div></li>
<li><span class="num">4</span>
<div>
Änderungen mit <strong>Wochenplan speichern</strong> übernehmen.
</div></li>
</ol>
</figure>

Ein leeres Ziel nutzt bei geeigneter Historie den gelernten Bedarf. Ohne genügend Daten gilt die Mindestgarantie. Prüfe die angezeigte Quelle, wenn die nächste Abfahrt aus einem anderen Profil als erwartet stammt. Das Fahrzeugportal und das Dashboard bearbeiten denselben Kalender.

## Was bedeutet die Mobilitätsgarantie?

<div class="tablewrap">

| Ziel                  | Bedeutung                                                            |
|-----------------------|----------------------------------------------------------------------|
| Mindest-SoC           | Zwingender Mobilitätsbedarf, sofern die Voraussetzungen erfüllt sind |
| Alltags-/Abfahrtsziel | Gewünschter oder gelernter Ladezustand                               |
| PV-Maximum            | Optionale obere Grenze für Überschuss                                |
| Fahrzeug-Ladelimit    | Vom Auto angewandte Ladegrenze                                       |

</div>

Netzladung muss je Fahrzeug freigegeben sein, wenn Solarenergie nicht ausreicht. Netzladezeit und -leistung, Standortlimit sowie tatsächliche Verfügbarkeit des Autos können das Ergebnis begrenzen.

### Beispielrechnung

Bei 60 kWh nutzbarer Akkukapazität und einem Ziel von 70 % ausgehend von 40 % fehlen 18 kWh im Akku. Bei 9 kW tatsächlicher Nettoaufnahme dauert das mindestens zwei Stunden. Ladeverluste und Zeitpuffer können den geplanten Start vorziehen.

**Ziel ist keine physische Zusicherung**

Wenn das Fahrzeug nicht verfügbar ist, die Netzladung gesperrt ist oder die maximal zulässige Leistung nicht reicht, kann das Ziel verfehlt werden. Kontrolliere den Status rechtzeitig.

Technische Grundlage (Release 0.5.4.116)

\`portal_schedule.py\`, \`departure_targets.py\`, \`constraints.py\`, \`charging_state.py\`, \`frontend/pv-manager-ui-kit.js\`, \`vehicle_learning.py\`.

<div class="page-nav">

[← Auto mit PV-Überschuss laden](pv-laden.md)[Sofortladen mit Powercharge →](powercharge.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
