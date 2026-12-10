# ha-Zeitplan für Home Assistant

<div align="center">

**Flexible Zeitplanung mit Bedingungen, Kalendern und Benutzerrechten**

[![Open ha-Zeitplan in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=legospieler&repository=ha-zeitplan&category=integration)

Eine eigenständige lokale Home-Assistant-Integration, mit der sich wiederkehrende und einmalige Aktionen zentral planen, prüfen und verwalten lassen.

[Installation](#installation) · [Funktionen](#funktionen) · [Bedingungen](#bedingungen) · [Lovelace-Karten](#lovelace-karten) · [Rollen & Rechte](#rollen--und-rechteverwaltung) · [Saisonale Tage](#saisonale-tage) · [Sicherheit](#sicherheit-und-fehlerbehandlung)

</div>

---

## Lizenz

**Öffentlicher Rechteinhaber (Pseudonym):** LegoSpieler  
**Copyright:** © 2026 LegoSpieler

Die von LegoSpieler gehaltenen urheberrechtlichen Bestandteile von **ha-Zeitplan** – insbesondere der Integrationscode, die Lovelace-Karten, die Dokumentation und die Projektgrafiken – werden für das gesamte Projekt einschließlich aller zukünftigen Versionen und Weiterentwicklungen ausschließlich unter der **GNU Affero General Public License v3.0** veröffentlicht (**AGPL-3.0-only**). Es gilt die vollständige Lizenz in der Datei [LICENSE](LICENSE).

Die AGPL erlaubt auch kommerzielle Nutzung und Weitergabe unter ihren Bedingungen. Bei modifizierten Versionen, die über ein Netzwerk genutzt werden, gelten insbesondere die Quellcode-Angebotspflichten aus Abschnitt 13 der Lizenz.

Eigenständige Drittanbieter-Komponenten und Home Assistant selbst werden durch diese Projektlizenz nicht um-lizenziert; sie behalten ihre jeweiligen Lizenzbedingungen. Die direkten Laufzeitabhängigkeiten und ihre Lizenztexte sind in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) dokumentiert.

## Überblick

<img src="custom_components/zeitplan/brand/icon.png" alt="ha-Zeitplan – Uhr, Sonne und Automatisierung" width="180" />

Zeitplan ergänzt Home Assistant um eine zentrale, visuelle Zeitplanung. Zeitpläne werden direkt in Home Assistant gespeichert. Die Zeitplansteuerung berechnet kommende Termine; die Ausführungssteuerung prüft Bedingungen und führt Aktionen aus.

Typische Anwendungsfälle:

- Beleuchtung zu festen Uhrzeiten oder abhängig von Sonnenaufgang und Sonnenuntergang schalten.
- Rollläden und andere Geräte an ausgewählten Wochentagen und in bestimmten Wochenabständen steuern.
- Aktionen nur ausführen, wenn bestimmte Personen zu Hause oder nicht zu Hause sind.
- Mehrere Anwesenheitsregeln kombinieren, zum Beispiel: *Person A und B müssen zu Hause sein, Person C darf nicht zu Hause sein.*
- Zeitpläne an den Urlaubsmodus, Kalendertermine oder saisonale Zeiträume koppeln.
- Unterschiedliche Benutzer dürfen je nach Rolle nur bestimmte Zeitpläne und Geräte sehen oder bedienen.

Zeitplan arbeitet unabhängig von bestehenden Home-Assistant-Automationen. Bestehende Automationen werden weder ersetzt noch verändert.

## Funktionen

### Zeitplanung und Wiederholungen

Jeder Zeitplan besitzt einen Namen, einen Aktivierungsstatus und mindestens eine Zielaktion.

| Einstellung | Möglichkeiten |
|---|---|
| Ausführungszeit | Feste Uhrzeit, Sonnenaufgang oder Sonnenuntergang |
| Zeitverschiebung zum Sonnenereignis | Vor oder nach dem Sonnenereignis, in 5-Minuten-Schritten von -120 bis +120 Minuten |
| Wiederholung | Einmalig oder wöchentlich |
| Wochentage | Frei kombinierbare Wochentage |
| Wochenintervall | Jede Woche oder alle 2 bis 52 Wochen |
| Gültigkeit | Startdatum und optionales Enddatum |
| Einzeltermine | Einzelne Termine einer Serie aussetzen oder wieder aktivieren |

Bei einer einmaligen Ausführung wird das Startdatum als Ausführungstag verwendet. Bei einer wöchentlichen Serie bilden Startdatum und gewähltes Wochenintervall die Grundlage der Wiederholung.

Einzelne Termine können aus einer Serie ausgesetzt werden, ohne den Zeitplan oder die übrigen Termine zu verändern. Ausgesetzte Termine lassen sich später wieder aktivieren.

### Mehrere Aktionen pro Zeitplan

Ein Zeitplan kann bis zu 50 Zielaktionen enthalten. Jede Aktion besteht aus:

- einer Home-Assistant-Zielentität,
- einem passenden Home-Assistant-Dienst,
- optionalen Dienstparametern,
- einer eigenen Aktivierung bzw. Deaktivierung,
- der Einstellung, ob bei einem Fehler mit der nächsten Aktion fortgefahren werden soll.

Die Zielentität wird separat ausgewählt. Die Dienstparameter dürfen deshalb keine eigene Zielauswahl enthalten. Die Integration prüft beim Speichern, ob Zielentität und Dienst zusammenpassen und ob der Dienst in Home Assistant registriert ist.

Die Auswahl der Dienste und Parameter ist noch keine vollständige dynamische Abbildung sämtlicher Home-Assistant-Dienstschemata.

### Zentrale Entitätsverwaltung

Der Entitätskatalog wird aus der Home-Assistant-Entitätsregistrierung aufgebaut. Für die Auswahl stehen unter anderem Name, Entitäts-ID, Typ, Bereich und Etage zur Verfügung.

- Entitäten können zentralen Gruppen zugeordnet werden.
- Bereiche werden aus der Home-Assistant-Bereichsverwaltung übernommen.
- Etagen werden über den zugeordneten Bereich ermittelt.
- Die Entitätsauswahl kann nach Entitätengruppe, Etage, Bereich und Typ gefiltert werden. Nicht zugeordnete Entitäten lassen sich gezielt auswählen; „Alle Entitäten anzeigen“ bleibt als zusätzliche Freigabe erhalten.
- Eine globale Entitätssperre kann durch Administratoren gesetzt werden.
- Zielaktionen lassen sich zusätzlich innerhalb eines einzelnen Zeitplans separat deaktivieren.

Die zentrale Vorauswahl von Geräte-Trackern für Anwesenheitsbedingungen ist von der normalen Zielentitätsauswahl getrennt. Home-Assistant-Personen werden automatisch berücksichtigt.

## Bedingungen

Bedingungen werden unmittelbar vor der Ausführung ausgewertet. Ist eine Bedingung nicht erfüllt, wird die Zielaktion nicht ausgeführt. Mehrere Bedingungen können als verschachtelte UND- und ODER-Gruppen kombiniert werden.

- Bis zu 20 Bedingungen pro UND-/ODER-Gruppe.
- Bis zu 8 Verschachtelungsebenen.
- Nicht verfügbare oder unbekannte Zustände gelten aus Sicherheitsgründen nicht als erfüllt.

### Anwesenheit: zu Hause oder abwesend

Für Personen und zentral freigegebene Geräte-Tracker kann geprüft werden, ob sie zu Hause oder abwesend sind.

Beispiele:

- Person A ist zu Hause.
- Person B ist nicht zu Hause.
- Person A **UND** Person B sind zu Hause.
- Person A **UND** Person B sind zu Hause, während Person C **NICHT** zu Hause sein darf.
- Person A **ODER** Person B ist zu Hause.

### Zonenprüfung

Zusätzlich zur allgemeinen Anwesenheit kann geprüft werden, ob sich eine Person oder ein Geräte-Tracker in einer oder mehreren ausgewählten Home-Assistant-Zonen befindet.

Die Prüfung unterstützt beide Richtungen:

- **Muss in der Zone sein:** Die ausgewählte Person bzw. das Gerät muss sich in einer der ausgewählten Zonen befinden.
- **Darf nicht in der Zone sein:** Die Person bzw. das Gerät darf sich in keiner der ausgewählten Zonen befinden.

Eine Person kann in mehreren negativen Zonenprüfungen verwendet werden. Bei positiven Prüfungen ist eine Mehrfachverwendung derselben Person innerhalb der Zonenbedingungen nicht zulässig. So werden widersprüchliche Anforderungen vermieden.

### Zustands- und Binärbedingungen

- **Zustandsprüfung:** Vergleicht den aktuellen Zustand einer ausgewählten Entität mit einem festgelegten Wert.
- **Binärbedingung:** Prüft eine input_boolean- oder binary_sensor-Entität auf EIN oder NICHT EIN.

Damit lassen sich beispielsweise Freigaben, Betriebszustände oder externe Schaltbedingungen berücksichtigen.

### Zentraler Urlaubsmodus

Die Integration stellt den Schalter **switch.zeitplan_urlaub** bereit. Dieser Status gilt zentral für alle Zeitpläne und bleibt über einen Home-Assistant-Neustart erhalten.

Ein Zeitplan kann festlegen:

- keine Bedingung zum Urlaubsmodus,
- nur während des aktivierten Urlaubsmodus ausführen,
- nur außerhalb des Urlaubsmodus ausführen.

### Kalenderbedingungen

Kalenderbedingungen prüfen eine Home-Assistant-Kalenderentität zum geplanten Ausführungszeitpunkt.

Möglich sind:

- Prüfung, ob zu diesem Zeitpunkt ein Kalendereintrag aktiv ist,
- Prüfung anhand eines Suchtextes im Titel des Kalendereintrags.

Die Kalenderprüfung wird auch bei der Anzeige der aktuellen Bedingungsprüfung im Kalender berücksichtigt.

### Saisonbedingungen

Zusätzlich zu den einzelnen Bedingungen kann ein Zeitplan auf einen saisonalen Zeitraum begrenzt werden. Anfang und Ende können aus dem zentralen Katalog saisonaler Tage ausgewählt oder als festes Datum definiert werden.

Für Anfang und Ende sind Tagesverschiebungen möglich. Der Zeitraum kann außerdem umgekehrt werden: Die Bedingung gilt dann außerhalb statt innerhalb des definierten Zeitraums.

Beispiele:

- Nur während der Heizperiode.
- Nur zwischen selbst gepflegtem Saisonbeginn und Saisonende.
- Nur in der Adventszeit.
- Nicht während der Weihnachtszeit.

## Lovelace-Karten

Die Integration stellt mehrere eigenständige Lovelace-Karten bereit. Alle Kartennamen beginnen mit „Zeitplan –“. Auch die Beschreibungen in der Kartenauswahl kennzeichnen die jeweilige Aufgabe ausdrücklich: **Hauptkarte** für den Kalender, **Übersicht** für zusätzliche Informationen und **Verwaltung** für Konfiguration und Administration. Die Karten greifen auf denselben zentralen Datenbestand zu.

### Zeitplan – Kalender

Die zentrale Hauptkarte für den täglichen Gebrauch. Sie zeigt geplante Zeitpunkte übersichtlich in einer Kalenderansicht. Auf größeren Bildschirmen wird standardmäßig die Monatsansicht verwendet, auf kleineren Bildschirmen die Wochenansicht.

Der Kalender zeigt unter anderem:

- geplante Zeitpunkte und Zeitplannamen,
- Aktivierungs- und Ausführungsstatus,
- ausgesetzte Termine,
- eine zusätzliche Anzeige der aktuellen Bedingungsprüfung.

Die aktuelle Bedingungsprüfung zeigt, ob die Bedingungen anhand der gegenwärtigen Zustände erfüllt wären. Sie ist rein lesend und löst keine Aktionen aus. Beim Öffnen eines Termins können die einzelnen Prüfergebnisse eingesehen werden. Die Anzeige aktualisiert sich bei relevanten Zustandsänderungen und zusätzlich regelmäßig.

~~~yaml
type: custom:zeitplan-calendar-card
grid_options:
  columns: full
~~~

### Zeitplan – Übersicht – Verwendete Zielentitäten

Listet ausschließlich die in Zeitplänen verwendeten **Zielentitäten** auf. Unter jeder Entität erscheinen alle zugehörigen Serien mit Status, Aktion, Ausführungszeit, Wiederholung, Gültigkeitszeitraum und Bedingungen einschließlich saisonaler Zeiträume. Über „Serie öffnen“ gelangst du direkt zu den Details der jeweiligen Serie. Je nach Berechtigung stehen außerdem dieselben Aktionen wie in „Alle Zeitpläne“ zur Verfügung: Aktivieren/Deaktivieren, Bearbeiten, Kopieren und Löschen. Die Karte „Alle Zeitpläne“ zeigt dieselben ausführlichen Informationen zu Wiederholung, Gültigkeit und Bedingungen.

~~~yaml
type: custom:zeitplan-entities-card
~~~

### Zeitplan – Übersicht – Alle Zeitpläne

Zeigt alle Zeitpläne und bietet die Verwaltungsfunktionen zum Erstellen, Bearbeiten, Kopieren, Aktivieren, Deaktivieren und Löschen.

Die Übersicht kann nach Entität, Status, Typ, Bereich und Etage gefiltert werden.

~~~yaml
type: custom:zeitplan-schedules-card
~~~

### Zeitplan – Übersicht – Ausführungsprotokoll

Dokumentiert unabhängig von den aktuell vorhandenen Zeitplänen Ausführungen sowie Verwaltungsereignisse. Anlegen, Bearbeiten und Löschen werden mit dem Home-Assistant-Benutzer und Zeitstempel gespeichert. Gelöschte Zeitpläne bleiben mit ihren bisherigen Ausführungen nachvollziehbar. Administratoren konfigurieren die Aufbewahrung direkt in der Karte: 7, 30, 90, 180 oder 365 Tage oder unbegrenzt. Standard sind 90 Tage. Ältere Einträge werden beim Start und während des Betriebs automatisch entfernt.

~~~yaml
type: custom:zeitplan-history-card
~~~

### Zeitplan – Verwaltung – Saisonale Tage

Zentrale Administrationskarte zur Pflege des Saisonkalenders. Hier werden Kalenderquellen aktiviert und saisonale Tage verwaltet. Zusätzlich können eigene saisonale Tage angelegt werden.

~~~yaml
type: custom:zeitplan-season-card
~~~

### Zeitplan – Verwaltung – Rollen und Benutzer

Administrationskarte zur Verwaltung von Rollen, Berechtigungen und Benutzerzuordnungen.

~~~yaml
type: custom:zeitplan-roles-card
~~~

### Zeitplan – Verwaltung – Entitätengruppen

Administrationskarte zur Verwaltung von Entitätengruppen und der Zuordnung von Home-Assistant-Entitäten zu diesen Gruppen.

~~~yaml
type: custom:zeitplan-groups-card
~~~

## Rollen- und Rechteverwaltung

Die rollenbasierte Zugriffsbeschränkung ist bei einer Neuinstallation zunächst deaktiviert. Sie kann von einem Home-Assistant-Administrator in der Rollenkarte eingeschaltet werden.

In der Karte **Entitätengruppen** lässt sich außerdem zentral festlegen, welche `device_tracker` bei erweiterten Anwesenheitsbedingungen angeboten werden. Solange keine eigene Geräteliste gespeichert ist, stehen wie bisher alle Geräte-Tracker zur Verfügung. Wird eine Liste angelegt, erscheinen nur die darin ausgewählten Geräte. Home-Assistant-Personen bleiben immer zusätzlich verfügbar und werden weiterhin wie bisher in der einfachen Anwesenheitsauswahl angeboten. Über **Alle Geräte-Tracker wieder verwenden** lässt sich die Einschränkung jederzeit zurücksetzen.

Die Administration ist in zwei Karten aufgeteilt:

- **Rollenkarte:** Rollen, Funktionsrechte, Benutzerzuordnungen und Aktivierung der Zugriffsbeschränkung.
- **Gruppenkarte:** Entitätengruppen und Zuordnung der Entitäten zu Gruppen.

### Funktionsrechte

Jede Rolle kann unabhängig folgende Rechte erhalten:

| Recht | Bedeutung |
|---|---|
| Anzeigen | Zeitpläne und zugehörige Informationen sehen |
| Erstellen | Neue Zeitpläne anlegen |
| Bearbeiten | Bestehende Zeitpläne ändern |
| Löschen | Zeitpläne entfernen |
| Aktivieren / Deaktivieren | Zeitpläne bzw. deren Ausführung umschalten |

### Geltungsbereich einer Rolle

Eine Rolle kann zusätzlich auf bestimmte Ressourcen begrenzt werden:

- Entitätengruppen,
- Etagen,
- Bereiche,
- Entitätstypen bzw. Domains.

Die Einschränkungen einer Rolle gelten gemeinsam. Eine Entität muss also zum definierten Geltungsbereich dieser Rolle passen.

Ein Home-Assistant-Benutzer kann mehrere Rollen gleichzeitig erhalten. Die Funktionsrechte ergänzen sich; die Zugriffsbereiche werden anhand der jeweiligen Rollen geprüft. Eine Rolle erweitert damit die Rechte, ohne die Einschränkungen einer anderen Rolle pauschal aufzuheben.

Home-Assistant-Administratoren behalten immer Vollzugriff. Ist die Rollenfunktion deaktiviert, ist die rollenbasierte Beschränkung außer Kraft.

## Saisonale Tage

Der zentrale Saisonkalender unterstützt mehrere Kalenderquellen und eigene saisonale Tage.

### Kalenderquellen

| Kalender | Inhalt | Standard |
|---|---|---|
| Christlicher Kalender | Bewegliche und feste christliche Tage, Advents- und Osterbezüge | Aktiv |
| Islamischer Kalender | Islamische Feiertage und Gedenktage | Deaktiviert |
| Deutsche Feiertage (nicht kirchlich) | Derzeit Tag der Arbeit und Tag der Deutschen Einheit | Deaktiviert |
| Eigene saisonale Tage | Selbst definierte saisonale Tage | Immer verfügbar |

Die Kalenderquellen können unabhängig voneinander aktiviert werden. Werden christlicher und islamischer Kalender deaktiviert, bleiben eigene saisonale Tage weiterhin erhalten.

### Berechnungsarten

Eigene saisonale Tage können auf unterschiedliche Weise berechnet werden:

- festes Datum,
- Verschiebung relativ zum Ostersonntag,
- Verschiebung relativ zum ersten Advent,
- bestimmter Wochentag eines Monats (zum Beispiel zweiter Sonntag im Mai),
- bestimmter Wochentag vor einem festen Datum,
- islamisches Datum nach Hijri-Monat und -Tag.

Damit lassen sich auch wiederkehrende Tage pflegen, die nicht jedes Jahr auf dasselbe Kalenderdatum fallen.

Ostersonntag ist als zentrale Berechnungsgrundlage geschützt und kann nicht gelöscht oder bearbeitet werden. Andere saisonale Tage können verwaltet und gelöscht werden.

### Islamischer Kalender

Für die Berechnung islamischer Daten stehen die vorgesehenen Kalenderverfahren zur Auswahl. Zusätzlich kann eine manuelle Korrektur von -2 bis +2 Tagen eingestellt werden.

Islamische Feiertage können je nach Land, religiöser Gemeinschaft und örtlicher Festlegung abweichen. Berechnete Daten sind deshalb als Orientierung zu verstehen und sollten bei Bedarf lokal angepasst werden. Insbesondere Diyanet-Näherungen sind keine amtliche Bestätigung eines konkreten Feiertagsdatums.

## Zeitplansteuerung und Ausführung

Die Zeitplansteuerung verwendet einen zentralen Timer. Es wird nicht für jeden Zeitplan ein eigener dauerhaft laufender Timer angelegt.

- Nach Änderungen an Zeitplänen wird der nächste Termin neu berechnet.
- Sonnenaufgang und Sonnenuntergang werden anhand des in Home Assistant konfigurierten Standorts ermittelt.
- Die Zeitzone von Home Assistant wird berücksichtigt.
- Verpasste Termine während eines Home-Assistant-Neustarts werden nicht nachträglich ausgeführt.
- Ein Termin, der während des laufenden Betriebs deutlich verspätet erkannt wird, wird protokolliert und übersprungen statt verspätet ausgeführt.

## Sicherheit und Fehlerbehandlung

Zeitplan soll Fehler isolieren und nicht den Betrieb von Home Assistant gefährden.

### Fehler einzelner Aktionen

Fehler beim Aufruf eines Home-Assistant-Dienstes werden für die jeweilige Aktion protokolliert. Je nach Einstellung wird anschließend mit weiteren Aktionen desselben Zeitplans fortgefahren oder die Aktionskette beendet.

### Ausführung angehalten

Drei aufeinanderfolgende unerwartete Fehler im zentralen Ausführungspfad führen dazu, dass die Ausführung angehalten wird:

1. Die Ausführung wird angehalten.
2. Es werden keine weiteren Zeitpläne ausgeführt.
3. Der Fehlergrund wird gespeichert und als persistente Home-Assistant-Benachrichtigung angezeigt.
4. Der angehaltene Zustand bleibt auch nach einem Home-Assistant-Neustart erhalten.

Home Assistant und andere Integrationen laufen weiter. Nach Prüfung des Protokolls kann ein Administrator die Ausführung über **„Nach Prüfung fortsetzen“** in der Zeitplan-Karte manuell freigeben. Verpasste Ausführungen werden dabei nicht nachgeholt.

Das Ausführungsprotokoll ist auf die letzten 1.000 Einträge begrenzt.

## Installation

<!-- ha-marketplace:exclude-start -->

### Installation über den Home-Assistant-Marketplace

Der Marketplace ist ab Home Assistant 2026.11 direkt integriert. Eine separate HACS-Installation ist dafür nicht erforderlich.

1. In Home Assistant **Einstellungen → Marketplace** öffnen.
2. Oben rechts **Über Link hinzufügen** auswählen.
3. Unter **GitHub-Link** folgende Repository-Adresse eintragen: https://github.com/legospieler/ha-zeitplan
4. **Hinzufügen** auswählen. Falls der Marketplace nach dem Typ fragt, **Integration** auswählen.
5. Das Repository **ha-Zeitplan** in der Marketplace-Liste öffnen.
6. **Installieren** auswählen und die angezeigte Version bestätigen.
7. Nach Abschluss die Einrichtung von **ha-Zeitplan** starten. Falls du den Einrichtungsdialog schließt, kannst du die Integration später unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** hinzufügen.

Bei einer Neuinstallation kann Home Assistant die Integration in der Regel direkt laden. Bei Updates kann ein Neustart erforderlich sein; der Marketplace weist darauf hin.

Wenn ha-Zeitplan später im Marketplace-Katalog verfügbar ist, kann es dort direkt über die Suche gefunden werden. Bis dahin lässt es sich wie oben als benutzerdefiniertes Repository über den GitHub-Link hinzufügen.

### Manuelle Installation

1. Ein vollständiges Home-Assistant-Backup erstellen.
2. Das Repository öffnen: [github.com/legospieler/ha-zeitplan](https://github.com/legospieler/ha-zeitplan).
3. Über **Code → Download ZIP** das Repository herunterladen und entpacken.
4. Den Ordner custom_components/zeitplan nach /config/custom_components/zeitplan kopieren.
5. Home Assistant neu starten.
6. Die Integration unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** hinzufügen.

Der Zielordner muss direkt die Dateien manifest.json, __init__.py, config_flow.py und die übrigen Integrationsdateien enthalten.

### Lovelace-Ressource

Die JavaScript-Ressource wird bei der Einrichtung der Integration automatisch registriert. Falls die Karten nicht geladen werden, kann sie in Home Assistant unter **Einstellungen → Dashboards → Ressourcen** kontrolliert werden.

Die JavaScript-Ressource lautet:

~~~text
/zeitplan/zeitplan-card-0.5.9.js
~~~

Ressourcentyp: **JavaScript-Modul**.
<!-- ha-marketplace:exclude-end -->

## Sicherer erster Test

Vor dem Einsatz mit produktiven Geräten sollte die Integration kontrolliert getestet werden.

1. Einen einfachen Testzeitplan mit einer unkritischen Test-Entität anlegen.
2. Eine feste Uhrzeit wenige Minuten in die Zukunft legen.
3. Prüfen, ob der Zeitplan gespeichert und in den Karten angezeigt wird.
4. Prüfen, ob der nächste Ausführungszeitpunkt korrekt erscheint.
5. Prüfen, ob die Aktion einmalig ausgeführt und im Protokoll erfasst wird.
6. Danach Bedingungen, Wiederholungen und weitere Aktionen einzeln testen.

Für die ersten Tests keine sicherheits- oder komfortkritischen Geräte wie Heizungen, Türen oder Rollläden verwenden.

**Hinweis zum Entwicklungsstand:** Die automatisierten Prüfungen ersetzen keinen vollständigen Laufzeittest auf jeder Home-Assistant-Installation. Die Integration sollte zunächst in einer kontrollierten Umgebung getestet und überwacht werden.

## Lovelace-Designsystem

Alle sieben Lovelace-Karten verwenden ein gemeinsames Designsystem. Es vereinheitlicht Typografie, Abstände, Schaltflächen, Eingabefelder, Dialoge, Rahmen, Fokusdarstellung und mobile Darstellung. Die fachlichen Oberflächen bleiben auf ihre jeweilige Aufgabe zugeschnitten:

- **Kalender:** Kalendernavigation und Terminansicht.
- **Übersicht:** Zeitpläne, verwendete Zielentitäten und Ausführungsprotokoll. Kommende Termine werden weiterhin in der kombinierten Zeitplan-Übersicht angezeigt.
- **Verwaltung:** Saisonale Tage, Rollen und Benutzer sowie Entitätengruppen.

Alle Karten bieten eine manuelle Aktualisierung. Kalender- und Übersichtskarten sowie Verwaltungs- und Saisonkarten aktualisieren ihre Daten außerdem automatisch im 60-Sekunden-Rhythmus. Geöffnete Dialoge bleiben bei einer Hintergrundaktualisierung erhalten; die Oberfläche wird nach dem Schließen aktualisiert.

## Entwicklung und Qualitätssicherung

Die wichtigsten lokalen Prüfungen:

~~~bash
python -m unittest discover -s tests -v
python -m compileall -q custom_components/zeitplan
node --check custom_components/zeitplan/www/zeitplan-card.js
~~~

Für diese Prüfungen ist zusätzlich ein GitHub-Actions-Workflow eingerichtet.

## Versionierung

ha-Zeitplan verwendet semantische Versionen im Format **MAJOR.MINOR.PATCH**. Die aktuelle Entwicklungs-Beta ist **0.5.9-beta.2**; stabil veröffentlicht ist **0.5.8**. Es gibt keine zusätzliche Buildnummer.

Die Release-Erstellung wird durch eine Änderung der Version in `custom_components/zeitplan/manifest.json` ausgelöst. GitHub Actions erstellt daraus ein unveränderliches Release-Tag und veröffentlicht das GitHub Release. Der Home-Assistant-Marketplace bezieht Updates über die veröffentlichten GitHub Releases.

---

**Repository:** [github.com/legospieler/ha-zeitplan](https://github.com/legospieler/ha-zeitplan)
