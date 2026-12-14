<div class="breadcrumb">

[Handbuch](README.md) / Start

</div>

<div class="kicker">

Start · Version 0.5.5.1

</div>

# Erste Schritte

## Auf Home Assistant OS starten

[Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ffloriseibold-create%2Fpv-manager-apps). Bestätige die angezeigte Adresse. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die GitHub-Adresse hinzufügen.

In kurzer Zeit von der Übersicht zur ersten kontrollierten Ladung.

## Was du benötigst

- Eine eingerichtete Home-Assistant-Installation und die passende PV-Manager-Version.
- Funktionierende Geräteintegrationen für Wechselrichter, Speicher und – falls vorhanden – Wallbox und Fahrzeug.
- Bei Verwendung von PV Setup: Home Assistant mit Supervisor. Für EOS zusätzlich das separat installierte Originalprojekt.

Wenn PV Manager noch nicht installiert ist, beginne mit [Anlage einrichten](einrichtung.md). Wenn er bereits läuft, öffne das PV-Manager-Dashboard in Home Assistant.

## 1. Prüfe, ob die Anlage plausible Werte liefert

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/01-start-334a374.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/01-start-334a374.webp" loading="lazy" width="780" height="800" alt="Kopfbereich und Ladefenster" /></a>
Kopfbereich und Ladefenster · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Der Hauptschalter zeigt, ob der Manager aktiv ist.
</div></li>
<li><span class="num">2</span>
<div>
Tagesklasse und Automatikstatus erklären, mit welcher Betriebsart du arbeitest.
</div></li>
<li><span class="num">3</span>
<div>
Das Ladefenster benötigt eine zeitlich aufgelöste Prognose. Fehlende Prognosewerte sind kein Beweis, dass heute kein Solarstrom mehr kommt.
</div></li>
</ol>
</figure>

Vergleiche danach PV-Erzeugung, Hauslast und Netzfluss mit deiner Wechselrichter-App. Sind Werte unbekannt, vertauscht oder offensichtlich zu hoch, korrigiere die [Zuordnungen](inbetriebnahme.md), bevor du regelst.

## 2. Schließe das Fahrzeug an

Öffne **Wallboxen & EV**. Warte, bis die Wallbox das Fahrzeug als verbunden meldet. Bei einem bekannten Fahrzeug sollte der richtige Name in der Sitzung erscheinen. Ist das Auto unbekannt, kann es je nach Gastfreigabe über die Wallbox laden.

## 3. Wähle den normalen Betrieb

Aktiviere die Fahrzeugautomatik. Stelle ein passendes Alltagsziel und PV-Maximum ein. Plane einen Termin nur, wenn du eine bestimmte Abfahrt absichern möchtest. [So funktioniert die Fahrzeugplanung](abfahrt.md).

## 4. Beobachte einen vollständigen Start und Stopp

Prüfe, dass die Istleistung nach einem Start steigt und nach einem Stopp tatsächlich sinkt. Bei unbestätigten Befehlen nicht einfach weitere Starts auslösen.

**Erfolgreich eingerichtet**

Der Manager zeigt plausible Werte, die Wallbox meldet den richtigen Zustand, und die gemessene Leistung entspricht dem freigegebenen Betrieb. Erst jetzt solltest du zusätzliche Modi ausprobieren.

## Wie geht es weiter?

[Dashboard verstehen](dashboard.md) · [PV-Laden](pv-laden.md) · [Sofortladen](powercharge.md)

<div class="page-nav">

[← PV Manager Handbuch](README.md)[PV Manager installieren und einrichten →](einrichtung.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
