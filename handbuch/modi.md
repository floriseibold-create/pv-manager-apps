<div class="breadcrumb">

[Handbuch](README.md) / Bedienung

</div>

<div class="kicker">

Bedienung · Version 0.5.5.1

</div>

# Sondermodi und Winterbetrieb

Urlaub, Homeoffice, manuelle Überschussladung und Winterladen.

## Den passenden Modus wählen

<div class="tablewrap">

| Situation            | Funktion          | Wirkung                                                                   |
|----------------------|-------------------|---------------------------------------------------------------------------|
| Normaler Alltag      | Fahrzeugautomatik | Automatische Planung und Regelung                                         |
| Sofort Energie nötig | Powercharge       | Bewusster Override, Netzbezug möglich                                     |
| Urlaub               | Urlaubsmodus      | Abweichende Speicher- und Fahrzeugziele, keine normale Lernfortschreibung |
| Keine reguläre Fahrt | Homeoffice        | Kann normale Abfahrtsplanung verändern                                    |
| Kalte Heimkehr       | Winterladen       | Kann offenen Abfahrtsbedarf vorziehen                                     |
| Nur beobachten       | Observer          | Keine Gerätebefehle durch den Manager                                     |

</div>

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/05-einstellungen-87b207e.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/05-einstellungen-87b207e.webp" loading="lazy" width="748" height="1070" alt="Zentraler Konfigurationsbereich" /></a>
Zentraler Konfigurationsbereich · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

## Urlaub

Urlaub aktivieren und das tatsächliche Rückkehrdatum setzen. Standardwerte: Speicher maximal 60 %, Fahrzeugerhaltung 50 %, Rückkehrziel 100 % vier Tage vor Ende. Die Erhaltungsladung hängt von Prognose, Zeitfenster und Freigabe ab. Das Ladelimit allein lädt kein Auto. Prüfe bei Rückkehrvorbereitung die tatsächliche Ladeplanung und den verbundenen Fahrzeugzustand. Kein Fahrzeug an einem fremden Standort über die Heimsession steuern.

## Homeoffice

Die globale und fahrzeugbezogene Freigabe, zulässige Wochentage und Prüfzeit bestimmen die automatische Erkennung. Prüfe die nächste Abfahrt, wenn du von der üblichen Routine abweichst. Trage tatsächlich erforderliche Termine ausdrücklich ein.

## Winterladen

Der Schalter **Winterladen bei Heimkehr und Freigabe vor Abfahrt** ist standardmäßig aus. Der Grenzwert beträgt 7 °C anhand des Tagesminimums heute/morgen. Mit erlaubter Netzladung kann offener Abfahrtsbedarf bei kalter Heimkehr vorgezogen werden. Die Funktion ist kein direkter Befehl für die fahrzeuginterne Batterieheizung. Eine bestehende PV-Ladeanforderung wird nicht pauschal ersetzt.

**Versionshinweis**

Im Release 0.5.4.116 ist ein Regressionstest zur Kombination Winterladen/Netzpreis als fehlgeschlagen dokumentiert. Diese Kombination vor automatischer Nutzung am eigenen System prüfen.

## Observer

Der [Observer-Modus](inbetriebnahme.md#observer-fuer-einen-kontrollierten-vergleich) unterdrückt Gerätebefehle, auch manuelle STOP-Befehle. Er schaltet laufende Geräte nicht unabhängig ab.

Technische Grundlage (Release 0.5.4.116)

\`const.py\`, \`coordinator.py\`, \`engine.py\`, \`vehicle_thermal\*.py\`, \`execution_authority.py\`, Releasebericht 0.5.4.116.

<div class="page-nav">

[← Tagesplanung und Lernen](planung.md)[Akkudoktor EOS anbinden →](eos.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
