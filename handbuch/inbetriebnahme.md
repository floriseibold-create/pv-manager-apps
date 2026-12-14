<div class="breadcrumb">

[Handbuch](README.md) / Installation

</div>

<div class="kicker">

Installation · Version 0.5.5.1

</div>

# Anlage in Betrieb nehmen

Messwerte, Gerätefreigaben und sichere Grenzen kontrollieren.

<div class="path">

Bedienpfad Home Assistant → Einstellungen → Geräte & Dienste → PV Manager → Konfigurieren

</div>

## Vor dem ersten automatischen Betrieb

1.  Bringe laufende Geräte in einen sicheren Zustand und deaktiviere konkurrierende Steuerungen. Schalte den Manager aus; kontrolliere den tatsächlichen Gerätezustand.
2.  Vergleiche PV, Netz und Hauslast mit bekannten Messwerten. Prüfe Einheiten, Vorzeichen und Zeitstempel. Ein standortweiter Zähler darf nicht mehrfach summiert werden.
3.  Prüfe die Speicherwerte und die Zuordnung der physischen Min-/Max-Grenzen.
4.  Beobachte die Wallbox beim Verbinden, Laden und Stoppen. Prüfe, ob Soll- und Iststrom unterscheidbar sind.

## Maximale Fahrzeugstromstärke bestätigen

<div class="path">

Bedienpfad Konfigurieren → Parameter → Fahrzeugeinstellungen

</div>

Wähle jedes Fahrzeug, trage den tatsächlich zulässigen AC-Maximalstrom pro Phase ein und bestätige ihn ausdrücklich. Schließe die Parameterbearbeitung mit **Speichern** ab. Die Standardvorgabe 16 A ist keine Bestätigung der Hardware. Nach einer Änderung muss erneut bestätigt werden.

Ohne Bestätigung werden positive Start- und Leistungsbefehle für dieses Fahrzeug gesperrt. STOP bleibt grundsätzlich möglich, wenn Transport und Sicherheitszustand es zulassen.

## Parameter speichern

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/05-einstellungen-d59643c.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/05-einstellungen-d59643c.webp" loading="lazy" width="748" height="1790" alt="Konfiguration mit Themenkarten" /></a>
Konfiguration mit Themenkarten · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Öffne die passende Themengruppe – hier Betrieb &amp; Anwesenheit.
</div></li>
<li><span class="num">2</span>
<div>
Die Einstellungen für Laden und Mobilität liegen in einem eigenen Abschnitt.
</div></li>
</ol>
</figure>

Dashboard-Entitäten wirken je nach Einstellung unmittelbar. Der HA-OptionsFlow sammelt Parameteränderungen bis zum Speichern bzw. Verwerfen. Geräteoperationen können eigene Speicherabläufe haben.

## Observer für einen kontrollierten Vergleich

Observer ist eine reine Beobachtungs- und Protokollierungsart, keine Notabschaltung. Zuerst Manager aus, offene Aufträge und Recovery abarbeiten und den sicheren Gerätezustand bestätigen. Bei zuvor verwaltetem EV muss eine frische Leistungsmessung höchstens 50 W zeigen. Dann Observer aktivieren und bei Bedarf Manager wieder einschalten. Zum Rückwechsel zuerst Manager aus, Observer aus, anschließend bewusst wieder freigeben.

## Versorgungsgruppen und Phasen

Bei mehreren Wallboxen ordnest du jede Wallbox einer Versorgungsgruppe zu. Eltern- und Untergruppen müssen der tatsächlichen Verteilung entsprechen. Setze Stromlimits pro Phase, Leistungsgrenzen und Reserven anhand der realen Installation. Messbasierte Gruppen brauchen frische, korrekt gebundene Phasensensoren. Phasenwechsel nur bei geeigneter, unabhängig abgesicherter Hardware. Keine Schaltung unter Last erzwingen.

**Elektrische Abnahme**

Die Software ersetzt keine Sicherung, keinen Fehlerstromschutz, kein BMS und keine unabhängig sichere Phasenumschaltung. Die Bestätigung der Hardwaregrenzen muss auf realer Prüfung beruhen.

## Abschlusskontrolle

Öffne **Wartung & Abnahme** sowie **Diagnose**. Erst wenn die Rollen plausibel sind, aktiviere die Automatik und beobachte Start, Regelung und Stopp. [Zur Fehlerhilfe](fehlerhilfe.md).

Technische Grundlage (Release 0.5.4.116)

\`commissioning.py\`, \`ev_current_safety.py\`, \`config_flow.py\`, \`execution_authority.py\`, \`site_power_budget.py\`, \`group_load_api.py\`, \`phase_control.py\`, \`dashboard.py\`.

<div class="page-nav">

[← PV Manager installieren und einrichten](einrichtung.md)[Dashboard und Energiefluss →](dashboard.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
