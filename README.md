# tus BERNE – Digitales Fußball-Infoboard und QR-Code-Homepage

**EINMAL BERNE IMMER BERNE**

Öffentliche, mobilfreundliche Ergänzung zum digitalen Infoboard der Fußballabteilung **tus BERNE**.

- **Homepage:** https://kuhfi.github.io/tusberne-infoboard/
- **Mannschaften:** https://kuhfi.github.io/tusberne-infoboard/files/mannschaften.html
- **Repository:** https://github.com/kuhfi/tusberne-infoboard
- **Produktivzweig:** `main`
- **Dokumentationsstand:** 23.10.2026

> **Wichtig:** Die öffentliche GitHub-Pages-Homepage und die Anzeige auf dem Raspberry-Pi-Fernseher sind getrennte Systeme. Dieses Repository enthält ausschließlich die öffentliche Website und ihre Exportprogramme. Es ist **kein vollständiges Abbild der Pi-Konfiguration**.

## Aktueller Projektstand

Die Website läuft produktiv und wird vom Raspberry Pi automatisch mit freigegebenen Informationen versorgt. Die Gestaltung ist blau-weiß (Vereinsblau `#0055A5`), nutzt das originale Vereinslogo und den Vereinsslogan. Die Startseite besitzt **vier Bereiche**, aber **keine Suchfunktion**. Für den Zugang vor Ort wurde ein separater QR-Code-Aushang gestaltet; ob und wo er bereits montiert ist, wird hier nicht vorausgesetzt.

Die Anzahl und Auswahl der Inhalte verändern sich durch die Synchronisierung. Maßgeblich ist stets [`data/content.json`](data/content.json), **nicht** eine fest eingetragene Anzahl in dieser README.

| Bereich | Öffentlich sichtbare Inhalte und Quellen |
| --- | --- |
| **1 – Training** | Trainingspläne Berner Allee und „3 für FARBE“ (Farmsen) aus den bestehenden Pi-HTML-Dateien; freigegebene Trainingsgrafiken. |
| **2 – Belegung** | Kabinenbelegungsplan für Heimspiele, verlinkte Fußballraumbelegung und Kabinenzuordnung für das Training. Der Kabinenplan startet immer auf **Seite/Woche 1**, auch wenn keine Spiele eingetragen sind. |
| **3 – Tabellen / News** | Interaktive Fußballtabellen sowie freigegebene Bilder und optional PDF-Dokumente. Die festgelegte Reihenfolge wird mit `order` in `data/content.json` gesteuert. **Keine Wetterseite auf der Homepage.** |
| **4 – Mannschaften / Ansprechpartner** | Foto der Abteilungsleitung und eigene mobilfreundliche Mannschaftsübersicht mit freigegebenen Kontakten und Trainingszeiten. Quelle: https://tusberne-fussball.de/teams/; im Praxistest wurden 23 Mannschaften übernommen. |

Die Reihenfolge in **Tabellen / News** beginnt mit Fußballtabellen, gefolgt von Schiedsrichterkosten, Notfallfortbildung (09.01.2027), Jahresauftaktessen (22.01.2027), Dachwarnung, mobiler Sitzbank und Sternenbrücke. Die tatsächlich noch veröffentlichten Einträge stehen im Inhaltsverzeichnis; abgelaufene Termine/Grafiken müssen an der Quelle gepflegt bzw. entfernt werden.

## Google-Handyverwaltung für Kabinen (Vorbereitung 11.11.2026)

Die private Google-Tabelle **tus BERNE – Kabinenverwaltung (Daten)** ist erstellt.
Die mobile Apps-Script-Bearbeitungsseite und der neue ausschließlich lesende Pi-Abgleich
sind als Quellcode vorbereitet und automatisiert getestet. **Die Apps-Script-Web-App
ist noch nicht bereitgestellt und der Pi-Dienst noch nicht aktiviert.**
Die bisherige Kabinenautomatik läuft daher unverändert.

- Apps-Script-Quellen: `apps_script/Code.gs`, `apps_script/Index.html`, `apps_script/appsscript.json`
- Installations- und Aktivierungsanleitung: `docs/kabinen-google-mobile.md`
- Private Tabelle: https://docs.google.com/spreadsheets/d/1U8PoGl6_vGeLxFBryIL0JVBZPw9RAtFnHbQeoov_spc/edit
- Öffentliche, datensparsame Automatik-Vorlage: `data/kabinen_auto_data.json`
- Pi-Abruf: `scripts/pi_google_cabins_sync.py`, Timer `berne-cabins-google-sync.timer`
- Nach vollständiger Aktivierung werden manuelle Korrekturen vor dem öffentlichen Export
  aus dem privaten Google-Lesecache berücksichtigt.
- **Nicht** die alte lokale Admin-Anwendung auf Port 8765 als Alternative aktivieren;
  der produktive Pi-Server kann diesen Port bereits verwenden.

## Datenfluss und automatische Aktualisierung

```text
Google Drive (vier öffentliche Kachelordner) ──┐
                                               ├──> Raspberry Pi
Öffentliche Vereins-/Spieldaten ───────────────┘       │
                                                       │ geprüfte Exporte
                                                       v
                                    Git-Arbeitskopie -> GitHub main
                                                          │
                                                          v
                                                    GitHub Pages
                                                          │
                                                          v
                                                QR-Code-Homepage
```

Die bestehenden Datenquellen und die lokale Pi-Anzeige werden durch den GitHub-Export nicht umgebaut.

### Google Drive → Pi

- Quellstruktur: Drive-Ordner `tus-BERNE-Infoboard-Hochkant` mit `Kachel1` bis `Kachel4`. Bei gleichnamigen alten Drive-Ordnern muss die **tatsächlich produktive Quelle** geprüft werden.
- Zuständig: `berne-portrait-sync.timer` / `berne-portrait-sync.service` (Solltakt ca. **2 Minuten**).
- Das bestehende Pi-Skript `portrait-drive-sync.sh` synchronisiert die Kacheln und schreibt `portrait-content/manifest.json`.
- Danach prüft `scripts/pi_drive_attest.py` bei vollständigem Abgleich die Bilder/PDFs gegen Drive und erzeugt die Bestätigung `drive-publication-verified.json`.

### Pi → GitHub → Homepage

- Zuständig: `berne-github-public-sync.timer` / `berne-github-public-sync.service` (Solltakt ca. **10 Minuten**).
- Einstiegspunkt: `scripts/pi_public_publish.sh`. Im Standardmodus `--dry-run` werden nur Exporte geprüft; `--publish` ist der produktive Veröffentlichungsmodus.
- Das Skript prüft Git-Arbeitskopie und `main`, holt den GitHub-Stand per Fast-Forward, erstellt die freigegebenen Inhalte und führt **nur bei Änderungen** Commit/Push aus.
- Nach einem fehlgeschlagenen Push werden **lokal ausstehende Commits** beim nächsten geeigneten Lauf erneut hochgeladen, auch ohne neue Inhaltsänderung.
- Veröffentlichte Homepage: **GitHub Pages** aus `main` / Repository-Wurzel.

| Exportskript | Aufgabe |
| --- | --- |
| `scripts/pi_public_sync.py` | Freigegebene Bilder/PDFs aus den Kacheln und bereinigte Fußballtabellen |
| `scripts/pi_drive_attest.py` | Vollständigkeitsnachweis für den Drive-Abgleich |
| `scripts/pi_training_export.py` | Trainingspläne Berne/Farmsen als JSON |
| `scripts/pi_cabins_export.py` | Öffentlicher Kabinenplan ohne interne Berechnungs-/Quelldetails |
| `scripts/pi_teams_export.py` | Mannschaften, Ansprechpartner und Trainingszeiten aus dem Pi-Cache |
| `scripts/pi_public_publish.sh` | Plausibilitätsprüfung, Git-Abgleich, Commit und Push |

### Sicherheits- und Fehlergrenzen

- **Nur freigegebene, ausdrücklich öffentliche Inhalte** dürfen exportiert werden. Kein Export von Zugangsdaten, internen Raumkalendern oder privaten Konfigurationsdateien.
- Eine bereits veränderte Git-Arbeitskopie oder ein unerwarteter Branch führt zum **Abbruch statt Überschreiben**; bei Blockaden zuerst Ursache anhand des Git-Status prüfen.
- JSON-, Tabellen-, Trainingsplan- und Mannschaftsdaten werden vor der Veröffentlichung plausibilisiert. Bei bestimmten fehlerhaften Einzelquellen bleiben die zuletzt veröffentlichten Daten erhalten.
- **Löschschutz:** Automatisches Entfernen aus dem öffentlichen Index erfordert einen vollständigen, zur Manifest-Prüfsumme passenden Google-Drive-Nachweis (maximal **45 Minuten** alt). Mehr als **3 Löschungen** pro Dateityp/Abgleich werden blockiert. Bei fehlendem Nachweis bleiben frühere öffentliche Einträge erhalten.
- Unterstützte Uploadformate: `png`, `jpg`, `jpeg`, `webp` (max. **15 MiB**) und `pdf` (max. **20 MiB**). Allgemeine HTML-Dateien aus den Kacheln werden **nicht** pauschal öffentlich kopiert; Trainingspläne werden gesondert exportiert.
- Wenn GitHub nicht erreichbar ist, bleibt die bereits veröffentlichte Homepage auf ihrem vorherigen Stand; der Pi-Exporter verändert die laufende TV-Anzeige nicht. Das **vollständige** Verhalten bei längeren Netzwerk-/Google-Drive-Ausfällen ist noch nicht kontrolliert getestet.

## Projektdateien

| Pfad im Repository | Bedeutung |
| --- | --- |
| `index.html` | Startseite mit vier auswählbaren Bereichen (ohne Suche) |
| `assets/styles.css`, `assets/app.js` | Design, Filter, sichere Linkbehandlung |
| `assets/tus-berne-logo.svg` | Originales Vereinslogo für die Homepage |
| `data/content.json` | Öffentliches Inhaltsverzeichnis, Reihenfolge und Links |
| `data/training-berne.json`, `data/training-farmsen.json` | Exportierte Trainingspläne |
| `data/fussball_live_data.json` | Bereinigte Fußball-Livedaten |
| `data/kabinen_live_data.json` | Öffentliche Kabinenbelegung |
| `data/teams.json` | Freigegebene Mannschafts- und Kontaktdaten |
| `files/trainingsplan.html`, `files/kabinen-belegungsplan.html`, `files/fussball-tabellen.html`, `files/mannschaften.html` | Mobilfreundliche Unterseiten |
| `files/` | Öffentliche Grafiken, PDFs und weitere veröffentlichte Dateien |
| `scripts/pi_system_status.sh`, `scripts/pi_status_ampel.py` | Rein lesende Diagnose auf dem Raspberry Pi |
| `tests/` | Automatisierte Offline-/Regressionstests |

## Betrieb und Diagnose auf dem Raspberry Pi

Beim Systemcheck vom **23.10.2026, 11:55 Uhr (CEST)** waren **12/12 erwartete Timer aktiv**, die überprüften Dienste erfolgreich, der Drive-Abgleich frisch, die lokale Git-Arbeitskopie sauber und die SD-Karte zu **28 %** belegt. Das ist eine **Momentaufnahme**, keine permanente Überwachung.

Die Pi-Anzeige wird über `berne-infoboard.service` betrieben; am 23.10. war sie aktiv, für den Autostart aktiviert und mit `Restart=always` konfiguriert. Der ältere `berne-drive-sync.timer` war **deaktiviert** und wird nicht zusätzlich aktiviert.

### Kompakte Ampel (nur lokal, nicht auf TV oder Homepage)

```bash
python3 -B /home/kuhfi/tusberne-github-sync/scripts/pi_status_ampel.py
```

Ausgabe in **GRUEN**, **GELB** oder **ROT** für TV-Dienst, Timer, Synchronisierung, Datenaktualität, Git-Arbeitskopie, Backups und SD-Speicher. Am 23.10. bestanden **11/11 zugehörige Offline-Tests**; der lokale Praxislauf lieferte **10/10 GRUEN**. Die Ampel fragt GitHub nicht live ab und kontrolliert nicht das tatsächliche TV-Bild.

### Ausführliche, ebenfalls rein lesende Diagnose

```bash
bash /home/kuhfi/tusberne-github-sync/scripts/pi_system_status.sh
```

Weitere gezielte, lesende Befehle:

```bash
systemctl list-timers --all --no-pager
systemctl status berne-infoboard.service --no-pager
systemctl status berne-portrait-sync.service --no-pager
systemctl status berne-github-public-sync.service --no-pager
journalctl -u berne-portrait-sync.service --since "today" --no-pager -n 50
journalctl -u berne-github-public-sync.service --since "today" --no-pager -n 50
git -C /home/kuhfi/tusberne-github-sync status --short
```

Ein `inactive` bei erfolgreich abgeschlossenen **One-Shot-Services** ist für sich genommen kein Fehler; Resultat, Exit-Code und Timerstatus sind mitzubewerten.

### Wiederkehrende Störungen

| Beobachtung | Erste Prüfung | Verhalten / Einschränkung |
| --- | --- | --- |
| Drive-Manifest veraltet | Portrait-Timer und `journalctl`; DNS-/Netzverbindung prüfen | Ohne gültigen Drive-Nachweis werden Löschungen der Homepage-Einträge blockiert. Am 23.10. traten morgens DNS-Timeouts auf; spätere Synchronisierungen waren wieder erfolgreich. |
| GitHub-Homepage bleibt alt | GitHub-Sync-Service, lokalen Branch und `git status --short` prüfen | Push wird bei Netzfehlern erneut versucht. **Nicht** unbesehen `git reset --hard` einsetzen: eine unsaubere Arbeitskopie kann schützenswerte lokale Änderungen enthalten. |
| Einzelne Tabellen/Pläne fehlen oder sind alt | Quelldaten und zugehörigen Exportdienst prüfen | Fehlerhafte/fehlende Daten können von der Exportlogik zurückgewiesen werden. |
| Systemampel gelb/rot | Ausführliche Diagnose und letzten Service-Lauf ansehen | Es werden **keine automatischen Reparaturen** oder Neustarts durch die Ampel ausgeführt. |

## Backups und Wiederherstellung

Auf dem Pi ist `berne-backup-daily.timer` aktiv (täglicher Lauf gegen **07:00 Uhr**). Die Sicherung vom **23.10.2026** wurde laut `backup-status.txt` lokal auf Extrahierbarkeit/Metadaten geprüft sowie nach Google Drive hochgeladen und durch Rücklesen verifiziert.

**Nicht nachgewiesen:** Wiederherstellung auf Ersatzhardware bzw. vollständiger Start des Systems **aus dieser Sicherung** (`hardware_restore_tested: false`). Die vorhandene `.tar.gz`-Datensicherung ist **nicht automatisch ein vollständiges bootfähiges SD-Kartenabbild**. Ein regulärer Raspberry-Pi-Neustart wurde am **23.10.2026** durchgeführt; anschließend meldete die Systemampel **10/10 GRUEN** (12/12 erwartete Timer aktiv, Dienste erfolgreich, Drive-Synchronisierung frisch). Die TV-Bildausgabe während der geplanten Betriebszeit wurde damit noch nicht gesondert nachgewiesen.

**Vertraulichkeit:** Backups enthalten auch Anwendungs-Zugangsdaten. Sie bleiben außerhalb dieses **öffentlichen** GitHub-Repositories; keine Archive, Backup-Statusdateien mit sensiblen Metadaten, Tokens, SSH-Schlüssel oder lokale Konfigurationsdateien hier veröffentlichen.

## Entwicklung und Regressionstests

Änderungen am Code möglichst über eigenen Branch → Pull Request → Tests → Merge in `main` durchführen; produktive Pi-Dienste und die TV-Anzeige nicht ohne Sicherung umbauen.

```bash
python3 -m unittest discover -s tests -v
```

Die exportierten Inhalte werden außerdem durch die produktiven Skripte vor einem Commit validiert. Automatische Tests ersetzen jedoch keinen Praxistest auf dem Raspberry Pi.

## PDF-Praxistest und Google-Drive-Aufräumen (23.10.2026)

### PDF-Veröffentlichung

- **Erfolgreich geprüft:** Die Datei `06 Hallentraining 2026-2027.pdf` wurde im produktiven Google-Drive-Ordner `tus-BERNE-Infoboard-Hochkant/Kachel1` erkannt, automatisch nach GitHub übertragen und auf der öffentlichen Homepage als „Hallentraining 2026-2027“ verlinkt.
- Auf der Homepage wurde die Kachel „Training“ dadurch vorübergehend von **5 auf 6 öffentliche Einträge** erweitert.
- **Öffnen auf Desktop und Smartphone wurde praktisch bestätigt.**
- Die PDF wurde anschließend wieder aus der produktiven Google-Drive-Kachel entfernt. **Auch der Löschtest ist erfolgreich:** Der Raspberry Pi veröffentlichte den aktualisierten GitHub-Stand automatisch; danach enthielt `data/content.json` wieder **17 statt 18 Einträge** (Kachel Training **5 statt 6**). Der PDF-Eintrag **und die PDF-Datei** waren auf GitHub `main` nicht mehr vorhanden (geprüft am 23.10.2026).

### Google-Drive-Struktur und sichere Aufräumarbeiten

- **Produktiv:** `tus-BERNE-Infoboard-Hochkant` mit `Kachel1` bis `Kachel4`, den Anzeigezeiten-Tabellen und ergänzenden Betriebsordnern.
- **Eigenständige Querformat-Struktur:** `tus-BERNE-Infoboard-Quer` mit eigenen Kacheln. **Nicht** als doppelte Hochkant-Kopie behandeln und ohne Prüfung nicht verschieben oder löschen.
- In `Entwicklung & Diagnose` wurde der Ordner **„Archiv – alte Entwürfe und Prüfnotizen 2026“** eingerichtet. Dorthin wurden **8** ältere Dateien verschoben (zwei frühere Padlet-Vorschau-Skripte, drei Prüfnotizen, drei historische ZIP-Pakete). Das ist eine **reversible Ablageverschiebung**, keine Löschung.
- **Nicht angefasst:** produktive Kachelordner, Querformat-Ordner, Anzeigezeiten, Padlet-Exporte, Backup-Ordner, aktuelle Entwicklungs- und Diagnosewerkzeuge. Der Google-Drive-Speicherplatz wird durch bloßes Verschieben nicht geringer.

## Noch offen (Stand 23.10.2026)

- **PDF-Praxistest abgeschlossen:** Automatisches Hinzufügen aus Drive, GitHub-Veröffentlichung, Öffnen auf Desktop und Smartphone sowie automatische Entfernung aus `data/content.json` und dem GitHub-Dateibestand wurden erfolgreich geprüft. Keine weitere PDF-Testaktion erforderlich.
- **Technische Abnahme:** Tatsächliches TV-Bild nach einem planmäßigen Einschalten sowie kontrollierter längerer Netz-/Drive-Ausfall noch nicht nachgewiesen; regulärer Pi-Neustart mit 10/10 grünen Statusprüfungen bereits bestanden.
- **Wiederherstellung:** Hardware-Restore bzw. bootfähiges, getestetes Ersatzmedium weiterhin nicht nachgewiesen.

Die zuletzt bestätigten Betriebsdaten dienen als Ausgangspunkt für spätere Kontrollen, nicht als Garantie für den zukünftigen Zustand.

## Kabinenautomatik – Änderung vom 25.11.2026

Die Heimkabinenvergabe berücksichtigt aktualisierte Mannschaftsprioritäten und die bevorzugte Belegung von Kabine 2. Bei zeitlichen Konflikten entscheidet die Prioritätsreihenfolge; sofern zulässig, wird auf die andere Heimkabine ausgewichen. Die Drei-Stunden-Regel, die öffentliche JSON-Struktur und der Google-Korrekturweg bleiben erhalten.

Die private Pi-Programmänderung wurde durch Selbsttests und 14 gezielte Vergabeszenarien geprüft. Die reguläre Datenübertragung und die Anzeige auf dem TV und der Homepage wurden am 25.11.2026 bestätigt. Zwei Pages-Veröffentlichungen scheiterten beim Deployment mit HTTP 500, obwohl die Builds erfolgreich waren. Die erneute Ausführung des fehlgeschlagenen Deployments war erfolgreich. Bei ähnlichen Störungen zunächst Repository-Daten und Pages-Workflow getrennt prüfen; keine unnötigen Eingriffe in den Raspberry Pi vornehmen.

## Fußballtabellen im Portal – 17.12.2026

Das [öffentliche Fußballportal](https://kuhfi.github.io/tusberne-infoboard/files/fussball-tabellen.html) zeigt pro Mannschaft genau eine aktuelle Feldtabelle. Die frühere Rückblick-Auswahl ist nicht mehr vorhanden. Der Platzbildschirm nutzt einen eigenen Raspberry-Pi-Anzeigepfad; diese Änderung stellt dessen Anzeige nicht um.

- **Anlass:** Der bisherige Export konnte bereits ein Spiel der neuen Runde anzeigen, während Ligazeile und Tabelle noch aus dem Herbst stammten.
- **Ablauf:** `scripts/football_competitions.py` ermittelt die verfügbare Feldstaffel auf FUSSBALL.DE und übernimmt Ligabezeichnung und Tabellenzeilen aus derselben Quelle. Mannschaft, Spielzeit und Staffel werden abgeglichen. Der Portalexport `scripts/pi_public_sync.py` schreibt das Ergebnis nach `data/fussball_live_data.json`; die Seite `files/fussball-tabellen.html` zeigt diesen Stand an. Bei nicht erreichbarer oder nicht eindeutig zuordenbarer Quelle bleibt innerhalb derselben Saison ein bereits verifizierter Stand erhalten. Hallen- und Pokalwettbewerbe werden nicht als Feldstaffeln übernommen.
- **Abgeglichene Runden:** 2.B (J2): U16-KK 07 Frühjahr; 3.C (J1): U14-KL 12 Frühjahr; 4.C (A3) 7er: U15-KK 77 7er Frühjahr; 2.D (J1): U12-LL 04 Winter; 3.D (A2)-S: U13-Single Winter. Hinzu kommt 7.D (J4) mit **U12 BZL 01 Winter**. Der Export ergänzt die 7.D nur bei nachgewiesener Feldstaffel bzw. behält ihren verifizierten Stand bei vorübergehendem Ausfall; liefert der Pi diese Mannschaft später selbst, entsteht kein doppelter Eintrag.
- **Veröffentlichung:** [Staffelabgleich](https://github.com/kuhfi/tusberne-infoboard/commit/7921ff9bff9e07ba92dbc6c431630758273a1fab), [nur aktuelle Tabelle](https://github.com/kuhfi/tusberne-infoboard/commit/00afff7fd2aeb76f336f5afb9f6741b892aceede), [7.D ergänzen](https://github.com/kuhfi/tusberne-infoboard/commit/8fe6ea96d0b7b857efd877461ad697982c145325). Beim ersten Pi-Publish nach dem Staffelabgleich erschien im Portal kurz der ältere Export. Seit der Korrektur liegt der Abgleich direkt im Export, unabhängig vom Startbefehl.
- **Prüfung:** Acht gezielte Fußballtests und 72 bestehende `test_pi*`-Tests bestanden. Der Live-Abgleich bestätigte die fünf aktuellen Runden ohne Rückblick sowie die 7.D mit vier Tabellenzeilen. Zwei fachfremde Fehler im vollständigen Testlauf (Kabinen-Admin-Daten und Anzahl der News-Einträge) traten bereits auf dem unveränderten Ausgangsstand auf. Die physische TV-Anzeige und der nächste automatische Pi-Lauf nach Aufnahme der 7.D wurden nicht separat abgenommen.
- **Wiederherstellung:** Die früheren Dateistände sind in Git erhalten; es wurde kein separates Pi-Backup für diesen reinen Portal-Eingriff erstellt. Bei einer Rücknahme nur die betroffenen Dateien aus dem passenden Vorgängerstand übernehmen bzw. den betroffenen Commit gezielt rückgängig machen. Automatisch erzeugte JSON-Daten anschließend mit dem dazu passenden Export erneut erzeugen und im veröffentlichten Portal prüfen. Nicht den gesamten Zweig zurücksetzen. Die spätere Dokumentation und andere Änderungen bleiben erhalten.

Der [HFV-Kalenderlink](docs/oeffentliche-pdf-dateien.md#externe-hfv-pdf-verweise--17122026) ist separat dokumentiert.

### Gemeinsame Fußball-Datenbasis – 17.12.2026

Nach der lokalen Integration auf dem Raspberry Pi (regulärer Lauf 10:40:16 MEZ mit 17 verifizierten Mannschaften) dient die bereits geprüfte lokale Fußball-JSON als gemeinsame Quelle für TV und Homepage. Der lokale Produzent übernimmt aktuelle Feldstaffel und Tabelle gemeinsam; die öffentliche Seite verwendet weiterhin nur freigegebene Felder.

- Bei `field_competitions_verified: true` übernimmt `scripts/pi_public_sync.py` die verifizierten Ligazeilen und Tabellen direkt, ohne zweite FUSSBALL.DE-Abfrage. Mannschaftsidentität, einheitliche Saison, öffentliche Staffel-URL und Tabellenstruktur werden geprüft. Die Tordifferenz (`goal_difference`) kurzer Wintertabellen bleibt erhalten.
- Fehlerhafte als verifiziert gekennzeichnete Daten werden nicht als Altformat behandelt. Nur bei fehlender neuer Markierung (z. B. Rücknahme der lokalen Integration) bleibt der bisherige Staffelabgleich als Kompatibilitätsweg verfügbar.
- Spielstatus, letzte/nächste Spiele, bisherige Feldfilter und unveränderte Zeitstempel bei identischen öffentlichen Inhalten bleiben erhalten. Keine privaten Konfigurationsdateien oder internen Team-IDs werden exportiert.
- Der vorhandene Publisher übernimmt GitHub-`main` per Fast-Forward vor dem Export. Keine neuen Timer, Dienste oder Pfade erforderlich.
- Neun gezielte Offline-Tests des Exportabschnitts mit isolierten Testdaten bestanden; die Regressionstests liegen in `tests/test_pi_football_export.py`. Der vollständige Repository-Testlauf und die Abnahme des neuen Exportzweigs im regulären Pi-Dienst stehen zum Änderungszeitpunkt noch aus.
- Rücknahme: ausschließlich den zusammengehörigen Export-/Test-/Dokumentationscommit revertieren; die lokale Fußballintegration bleibt dabei bestehen. Keine Rücksetzung des gesamten Zweigs.
