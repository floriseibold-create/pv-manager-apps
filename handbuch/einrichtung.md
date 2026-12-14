<div class="breadcrumb">

[Handbuch](README.md) / Installation

</div>

<div class="kicker">

Installation · Version 0.5.5.1

</div>

# PV Manager installieren und einrichten

Der vollständige Weg durch den fünfstufigen Setup Assistant.

## Vorbereitung

Sichere Home Assistant und – sofern verwendet – die EOS-Konfiguration. Installiere nur vollständige, vertrauenswürdige Releasepakete. Wechselrichter und Speicher müssen elektrisch fachgerecht installiert sein; eine Softwareerkennung ersetzt das nicht.

## 1. App im Store installieren

1.  [Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ffloriseibold-create%2Fpv-manager-apps). Bestätige die angezeigte Adresse. Alternativ unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die GitHub-Adresse hinzufügen.
2.  [PV Manager Setup Assistant öffnen](https://my.home-assistant.io/redirect/supervisor_app/?app=6ffcf73f_pv_manager_setup), **Installieren**, dann **Starten** und **Weboberfläche öffnen** wählen. Optional **In Seitenleiste anzeigen** aktivieren.

Das öffentliche Store-Repository ist unter https://github.com/floriseibold-create/pv-manager-apps erreichbar. Für die Installation ist kein GitHub-Konto erforderlich.

## 2. Anlage öffnen

<figure>
<img src="assets/img/setup-start-1280.webp" style="max-width:100%" alt="Setup Assistant mit leerer Beispielanlage" />
<figcaption>Originalansicht des Setup Assistant 0.5.5.1 mit simuliertem Home Assistant. Mobil auf Deutsch, Desktop auf Englisch.</figcaption>
</figure>

Ein gespeicherter Entwurf ist noch keine aktive Anlage. Du kannst einen Entwurf fortsetzen, ohne die Geräte bereits zu steuern.

## 3. Geräte auswählen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/07-setup-geraete-b655d7a.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/07-setup-geraete-b655d7a.webp" loading="lazy" width="780" height="1200" alt="Schritt 2 – Geräte auswählen" /></a>
Schritt 2 – Geräte auswählen · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Prüfe die gefundenen Geräte. Die Beispieldarstellung zeigt bewusst keine Erkennungstreffer.
</div></li>
<li><span class="num">2</span>
<div>
Die Expertensuche prüft geeignete lokale Netzwerke lesend.
</div></li>
<li><span class="num">3</span>
<div>
Mit <strong>Anlage zusammenstellen</strong> ergänzt du fehlende Geräte über passende Profile.
</div></li>
</ol>
</figure>

Wähle Geräte anhand ihrer tatsächlichen Identität, nicht nur nach Hersteller. Bei zwei gleichen Wechselrichtern muss jede physische Instanz einzeln zugeordnet sein. Die Expertensuche ist auf private IPv4-Netze und maximal 512 Hosts begrenzt.

## 4. Anlage zusammenstellen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/08-setup-anlage-34bddbd.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/08-setup-anlage-34bddbd.webp" loading="lazy" width="780" height="1590" alt="Schritt 3 – Wechselrichter auswählen" /></a>
Schritt 3 – Wechselrichter auswählen · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Wechsle die Gerätekategorie über die Register.
</div></li>
<li><span class="num">2</span>
<div>
Name und Profil müssen zum realen Gerät passen.
</div></li>
<li><span class="num">3</span>
<div>
Mit dem nächsten Schritt prüfst du die Anbindung, bevor du den Plan speicherst.
</div></li>
</ol>
</figure>

Fehlende Wechselrichter oder Speicher kannst du ausdrücklich überspringen. Weitere Geräte wie Wallbox, EV oder Wärmepumpe kannst du ergänzen. Wähle die Prognosequelle, falls vorhanden.

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/09-setup-speicher-104686b.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/09-setup-speicher-104686b.webp" loading="lazy" width="780" height="1520" alt="Speicherparameter im Anlagenentwurf" /></a>
Speicherparameter im Anlagenentwurf · Mobile Softwareansicht mit Beispieldaten
</div>
</figure>

Beim Speicher sind Kapazität, SoC-Semantik und physische Grenzen entscheidend. Setze nur herstellerseitig zulässige Werte. Siehe [Speicherparameter](parameter.md#speicher).

## 5. Anbindung prüfen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/17-setup-anbindung-63d2af6.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/17-setup-anbindung-63d2af6.webp" loading="lazy" width="780" height="2210" alt="Schritt 4 – Home-Assistant-Anbindung" /></a>
Schritt 4 – Home-Assistant-Anbindung · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Die Integrationen werden pro Gerät geprüft.
</div></li>
<li><span class="num">2</span>
<div>
Bei einem fehlenden Gerät startet <strong>Installieren &amp; einrichten</strong> dessen Einrichtungsdialog.
</div></li>
<li><span class="num">3</span>
<div>
Weitere Geräte im Entwurf prüfen; anschließend zur Zusammenfassung wechseln.
</div></li>
</ol>
</figure>

Die Gerätekarte im vierten Schritt zeigt, ob die benötigte HA-Integration eingerichtet ist. Falls nicht, verwende **Installieren & einrichten**. Ein fehlendes Community-Repository muss ggf. ausdrücklich hinzugefügt werden. Herstellerkonten und Modbus-Konfiguration werden in den jeweiligen Dialogen eingerichtet. Bei gleichen Geräten die konkreten HA-Geräte und Entitäten kontrollieren.

## 6. Zusammenfassung bestätigen

<figure class="walkthrough">
<div class="shot">
<a href="assets/img/10-setup-zusammenfassung-16e452d.webp" target="_blank" title="Bild in Originalgröße öffnen"><img src="assets/img/10-setup-zusammenfassung-16e452d.webp" loading="lazy" width="780" height="1140" alt="Schritt 5 – gespeicherten Plan vorbereiten" /></a>
Schritt 5 – gespeicherten Plan vorbereiten · Mobile Softwareansicht mit Beispieldaten
</div>
<ol>
<li><span class="num">1</span>
<div>
Kontrolliere die Liste der Geräte und die Prognosequelle.
</div></li>
<li><span class="num">2</span>
<div>
<strong>Setup-Plan speichern</strong> bereitet die Ersteinrichtung vor. Bei einer Bestandsanlage wird die Übernahme separat bestätigt.
</div></li>
</ol>
</figure>

Bei einer neuen Anlage den gespeicherten Plan anschließend über **PV Manager in HA hinzufügen** im Assistenten bestätigen. Bei einer bestehenden Anlage **In Home Assistant übernehmen** wählen und Änderungen einschließlich entfernter Geräte überprüfen.

**Noch nicht automatisch regeln**

Geräteerkennung und erfolgreiches Speichern bedeuten noch nicht, dass die Messwerte und Stellrollen richtig sind. Fahre mit der Inbetriebnahme fort.

## 7. Dashboard öffnen

Nach der Bestätigung liest der Assistent den registrierten Dashboard-Pfad. Über **Dashboard öffnen** gelangst du zu deiner Anlage.

<figure>
<img src="assets/img/01-start.webp" style="max-width:100%" alt="PV-Manager-Dashboard mit Beispieldaten" />
<figcaption>Dashboard mit Beispieldaten.</figcaption>
</figure>

[Weiter: Anlage in Betrieb nehmen](inbetriebnahme.md)

Technische Grundlage (Release 0.5.4.116)

\`pv_manager_setup/app/index.html\`, \`server.py\`, \`setup-guide.js\`, \`install.sh\`, \`README.md\`, \`config_flow.py\`.

<div class="page-nav">

[← Erste Schritte](erste-schritte.md)[Anlage in Betrieb nehmen →](inbetriebnahme.md)

</div>

PV Manager · Dokumentation 0.5.5.1 · [Prüfstand & Quellen](quellen.md)

[Zur Handbuchübersicht](README.md)
