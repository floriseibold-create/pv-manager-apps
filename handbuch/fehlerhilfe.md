<div class="breadcrumb">

[Handbuch](README.md) / Hilfe

</div>

<div class="kicker">

Hilfe · Version 0.5.5.1

</div>

# Fehler finden und beheben

## Repository oder Dashboard fehlt

Solange das Repository privat ist, benötigt der Supervisor selbst Lesezugriff. Eine GitHub-Anmeldung im Browser reicht dafür nicht aus. Ein privates Repository ohne eingerichteten Supervisor-Zugriff kann auf einem frischen HA OS nicht per Button installiert werden. Prüfe bei fehlendem Dashboard den Integrationsstatus unter Geräte & Dienste und öffne den Assistenten erneut.

Vom beobachteten Symptom zur Ursache, ohne blind Parameter zu verändern.

## Auto lädt nicht

**Prüfe in dieser Reihenfolge:**

1.  Ist der Manager aktiv und die Fahrzeugautomatik eingeschaltet? Prüfe, ob ein Sondermodus eingreift.
2.  Zeigt die Wallbox eine verbundene Sitzung und das richtige Fahrzeug? Ist der Fahrzeug-Maximalstrom bestätigt?
3.  Gibt es ausreichend freie Leistung für die kleinste zulässige Ladestufe? Ist der Speicher noch unter seiner Freigabeschwelle?
4.  Liegt eine Sperrzeit, Starttransaktion oder Gerätefehlermeldung vor? Öffne die Fahrzeugdetails und Diagnose.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/16-fahrzeugstatus-3ea57e5.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/16-fahrzeugstatus-3ea57e5.webp" loading="lazy" width="748" height="1168" alt="Geöffnete Fahrzeugdetails" /></a>
Geöffnete Fahrzeugdetails · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Der Bereich Fahrzeugstatus enthält aktuelle Lade- und Planungswerte.
</div></li>
<li><span class="num">2</span>
<div>
Soll- und Istwerte vergleichen; fehlende Werte bleiben als Strich sichtbar.
</div></li>
<li><span class="num">3</span>
<div>
Weitere Ladefunktionen nur verwenden, wenn das zugeordnete Gerät korrekt ist.
</div></li>
</ol>
</figure>

Wenn alle Freigaben stimmen, der Start aber nicht bestätigt wird, sichere das Protokoll und prüfe den lokalen Wallbox- bzw. Fahrzeugtransport.

## Stopp nicht bestätigt

Prüfe zuerst die reale Istleistung. Ein erfolgreicher HA-Service-Aufruf beweist keinen physischen Stopp. Ist weiterhin Stromfluss vorhanden, stelle den sicheren Zustand unabhängig vom Manager her und kontrolliere das Gerät. Wiederhole Befehle nicht blind. Exportiere die Logs des Zeitfensters.

## Wallbox zeigt Leistung, obwohl das Auto nicht lädt

Prüfe Wallboxzustand, Messwertalter und Quelle. Alte Tuya-Werte können in Attributen stehen bleiben; ein nicht ladender Zustand darf nicht als aktueller Ladefluss interpretiert werden. Prüfe die Profil- und Entity-Zuordnung statt einen festen Ersatzstrom einzutragen.

## Speicher lädt nur langsam

Vergleiche Istleistung und Ladelimit. Prüfe die GOOD-Tagespause, Temperaturzone, Hardwarelimit und Restbedarf. Wenn ein altes Ladelimit stehen bleibt, Readback und Wiederherstellung kontrollieren.

## Zu viel Netzbezug

Prüfe Powercharge, Mobilitätsgarantie, Winterladen und andere Verbraucher. Vergleiche den Netzsensor mit dem echten Zähler; veraltete Messwerte sind nicht 0 W. Gruppen- und Standortgrenzen nur anhand der tatsächlichen Anlage ändern.

## EOS wartet auf einen Plan

Prüfe EOS-Erreichbarkeit, Bridge, Ressourcenschalter, IDs, Solcast-Horizont und Modellvalidierung. Auf Shadow wechseln und Fahrplan aktualisieren. Ein nicht ausführbarer Plan darf diagnostisch bleiben. [EOS-Einrichtung](eos.md).

## Wärmepumpe übernimmt keinen Sollwert

Prüfe Opt-in, bestätigte elektrische Höchstleistung, dedizierte Stellrollen und Messfrische. Die lokale Sicherheitsprüfung kann bewusst eine positive Sollwertänderung unterdrücken. Nicht die Grenze umgehen.

## Unterstützung anfragen

Öffne **Diagnose** bzw. **Wartung & Abnahme** und exportiere über PV Setup das relevante Protokoll. Ein guter Fehlerbericht enthält Version, Uhrzeit, betroffene Geräte, erwartetes Verhalten, tatsächlichen Zustand und passende Logdaten. Zugangsdaten, Standort- und Fahrzeugdaten vor Veröffentlichung prüfen.

Technische Grundlage (Release 0.5.4.116)

\`diagnostics.py\`, \`decision_log.py\`, \`raw_trace.py\`, \`ev_measurements.py\`, \`execution_authority.py\`, \`eos_bridge.py\`.

<div class="page-nav">

[← Updates und Wiederherstellung](wartung.md)[Parameter nachschlagen →](parameter.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
