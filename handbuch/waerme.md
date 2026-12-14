<div class="breadcrumb">

[Handbuch](README.md) / Erweiterungen

</div>

<div class="kicker">

Erweiterungen · Version 0.5.5.1

</div>

# Wärmepumpen und flexible Verbraucher

Optionale Lasten mit sicheren Grenzen planen.

## Warmwasser und Raumwärme unterscheiden

Warmwasser und Raumheizung sind unterschiedliche thermische Speicher. Mindesttemperatur, Komfortziel und PV-Maximum erfüllen unterschiedliche Aufgaben. Ein Raumfühler ersetzt keinen Speicherfühler.

1.  Füge das passende Wärmepumpenprofil hinzu und ordne die realen Messrollen zu.
2.  Hinterlege die bestätigte maximale elektrische Leistungsaufnahme einschließlich Heizstab und ggf. gleichzeitig aktiver Verbraucher.
3.  Aktiviere die automatische Temperatursteuerung nur, wenn geeignete Stellrollen und Sicherheitsgrenzen existieren. Standardmäßig ist diese aus.
4.  Prüfe die tatsächliche Rückmeldung nach einer zulässigen Sollwertänderung.

**Elektrische Maximalleistung**

0 W bedeutet unbekannt, nicht kostenlos. Positive Manager-Temperaturbefehle benötigen eine deklarierte Leistungsgrenze. Herstellerregelung, Frostschutz und Hygienefunktionen bleiben maßgeblich; die Softwaredefaults ersetzen keine hygienische Auslegung.

## Flexible Haushaltsgeräte

Ein geplantes Gerät kann Energiebedarf, Laufzeit, frühesten Start und spätestes Ende besitzen. Autostart ist standardmäßig aus. Aktiviere ihn nur für geeignete Geräte mit ausdrücklich bestätigtem Steuerpfad. Unterbrich keinen laufenden Wasch- oder Spülgang durch einen pauschalen Stromabschaltbefehl.

## EOS für Wärme

Die 116 übermittelt vorhandene Kandidaten und Messrollen; das reale Wärmequellen-/Zonenmodell und Kennfeld müssen in EOS korrekt vorhanden sein. Die Planung kann optionale Vorwärmung lokal priorisieren, nicht direkt jede thermische Stellgröße übernehmen. Siehe [EOS](eos.md).

Technische Grundlage (Release 0.5.4.116)

\`climate_power.py\`, \`constraints.py\`, \`eos_native.py\`, \`coordinator.py\`, \`device_config.py\`.

<div class="page-nav">

[← Akkudoktor EOS anbinden](eos.md)[Meine Fahrzeuge →](portal.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
