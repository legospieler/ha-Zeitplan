# ZeitPlan 0.7 – Gemeinsamer Automationsmanager

## Ziel

ZeitPlan 0.7 führt Zeitpläne, ereignisgesteuerte Automationen und die
Heizungssteuerung auf ein gemeinsames technisches Automationsmodell. Die
Einstiegspunkte und Bedienoberflächen dürfen fachlich getrennt bleiben.

## Schritt 1: gemeinsames Datenmodell

`custom_components/zeitplan/automation.py` definiert ein
Home-Assistant-unabhängiges, versioniertes Automationsmodell:

- stabile Automations-ID und Name
- Typ `schedule`, `event` oder `heating`
- ein oder mehrere Trigger mit stabilen IDs
- optionale Bedingungen
- eine oder mehrere Aktionen mit stabilen IDs
- Quellmetadaten für Adapter und spätere Migration

Trigger- und Aktionskonfigurationen bleiben in diesem Schritt handlerneutral.
Die jeweiligen Provider/Handler werden in späteren PRs ergänzt.

## Rückwärtskompatibilität

Bestehende Zeitpläne bleiben in ihrem bisherigen Speicherformat und werden
nicht migriert oder neu gespeichert. `schedule_to_automation()` erzeugt eine
schreibgeschützte Sicht auf einen Legacy-Zeitplan:

- Die vollständige Zeitplankonfiguration bleibt im Zeit-Trigger erhalten.
- Die bisherige Bedingung wird unverändert übernommen.
- Jedes bisherige Ziel wird als `legacy_schedule_target` transportiert.
- Label-Auflösung, Dienstvalidierung, Ausführungsreihenfolge und
  `continue_on_error` verbleiben vollständig im bisherigen Ausführungspfad.

Die Adapter-ID des Zeit-Triggers und die Aktions-IDs werden deterministisch
aus der stabilen Zeitplan-ID abgeleitet. Der Adapter verändert das Quelldictionary
nicht.

## Bewusste Grenzen dieses Schritts

Dieses Modell wird in PR #1 noch nicht persistiert und ersetzt weder
`ScheduleEngine` noch die vorhandene Ausführung in `__init__.py`. Es gibt
keine Änderung am Storage-Key oder an der Storage-Version und keine
automatische Datenmigration.

Damit bleiben Release 0.6.2 und bestehende Installationen unverändert
ausführbar. Die spätere Dispatcher-Umstellung erfolgt erst nach separaten
Regressionstests in einem Folge-PR.

## Geplante Folgeschritte

1. Zentraler Dispatcher und Ausführungs-Kontext.
2. Gemeinsame Wiederholungs- und Abbruchsteuerung.
3. Trigger-Provider für Zustandsänderungen, Sensorwerte und Anwesenheit.
4. Heizungsprofile, Sollwerte und Prioritätsauflösung.
5. Editor und Verwaltungsoberfläche.


## Schritt 2: zentraler Dispatcher

`dispatcher.py` stellt den gemeinsamen Ausführungseinstieg bereit. Der
Dispatcher löst vor jeder Ausführung die aktuelle Automationsdefinition neu
auf, prüft Aktivierung und Trigger-ID, wertet die Bedingungen zum tatsächlichen
Auslösezeitpunkt aus und übergibt anschließend an den registrierten
Aktions-Executor.

Die Ausführung wird standardmäßig global auf einen Lauf gleichzeitig begrenzt.
Eine bereits laufende oder wartende Automation kann nicht ein zweites Mal
parallel gestartet werden. Fehler aus dem Aktions-Executor werden an den
aufrufenden Trigger-Provider weitergegeben. Beim Zeitplan-Provider greift
dadurch weiterhin die vorhandene Sicherheitsabschaltung des ScheduleEngine.
Beim Entladen der Integration wird der Dispatcher geschlossen; wartende Läufe
starten danach nicht mehr.

Die Zeitpläne aus 0.6.x werden jetzt über diesen Dispatcher geleitet. Die
Legacy-Aktionsausführung bleibt als Adapter erhalten: Label-Auflösung,
Entitätssperren, Benutzerberechtigungen, Service-Aufrufe, Reihenfolge und
`continue_on_error` ändern sich nicht. Es gibt weiterhin keine
Speichermigration und keine neuen Event- oder Heizungs-Trigger. Wiederholungs-,
Cooldown-, Mindestlaufzeit- und Abbruchregeln bleiben Folgearbeiten.


## Schritt 3: Wiederholungs- und Abbruchsteuerung

Der Dispatcher unterstützt eine optionale Cooldown-Zeit je Automation
(`execution.cooldown_seconds`, 0 bis 86400 Sekunden). Sie beginnt erst nach
einer erfolgreich abgeschlossenen Ausführung. Während des Cooldowns werden
weitere Trigger protokolliert und nicht ausgeführt. Der Cooldown kann gezielt
oder global über `reset_cooldown()` zurückgesetzt werden.

Ein Abbruch erfolgt kooperativ über `abort(automation_id)`. Wartende Läufe
werden vor dem Start beendet; laufende Aktionshandler erhalten ein
`asyncio.Event` im Ausführungskontext und können zwischen Aktionen darauf
reagieren. Bereits an Home Assistant übergebene Service-Aufrufe werden nicht
zurückgenommen. Beim Entladen setzt `stop()` alle Abbruchsignale und sperrt
neue Ausführungen.

Eine Mindestlaufzeit ist bewusst noch nicht enthalten: Sie benötigt
zustandsbehaftete Aktionen mit definierter Aktivierungs- und Rücksetzlogik.
Ein bloßer Timer im einmaligen Aktionslauf wäre fachlich wirkungslos.


## Schritt 4: Ereignisauslöser

`event_triggers.py` registriert Zustandsänderungen für die Entitäten aktiver
Ereignis-Automationen. Treffer werden ausschließlich an
`AutomationDispatcher.async_dispatch()` übergeben. Die Provider rufen keine
Home-Assistant-Dienste auf und umgehen weder Bedingungen noch Cooldown,
Serialisierung oder Abbruchsteuerung.

Unterstützte Trigger:

- `state`: exakter Zustandswechsel mit optionalem `from` und/oder `to`.
- `numeric_state`: Überschreiten eines `above`- oder Unterschreiten eines
  `below`-Grenzwerts. Eine optionale Hysterese definiert den Rücksetzpunkt,
  damit Messwertschwankungen nicht wiederholt auslösen.
- `presence`: Ankunft zu Hause, Verlassen des Zuhauses sowie Betreten oder
  Verlassen einer ausgewählten Home-Assistant-Zone für `person`- und
  `device_tracker`-Entitäten.

Ereignis-Automationen werden ergänzend zu den Legacy-Zeitplänen im vorhandenen
Store unter dem optionalen Schlüssel `automations` gespeichert. Der bestehende
Storage-Key und die Storage-Version bleiben unverändert. Die Verwaltung erfolgt
vorerst über die administrativen WebSocket-Kommandos
`zeitplan/automation/list`, `zeitplan/automation/save` und
`zeitplan/automation/delete`; eine Lovelace-/Editor-Oberfläche folgt separat.

Die erste Aktionsausführung unterstützt Home-Assistant-Dienstaktionen mit
einem expliziten Entitätsziel. Beim Speichern werden Dienste und Ziele geprüft;
bei der Ausführung wird die aktuelle Steuerberechtigung des gespeicherten
Erstellers erneut geprüft. Zusätzliche Bereichs-, Geräte- oder Etagenziele
innerhalb der Dienstdaten sind gesperrt. Die Ausführung wird im vorhandenen
Ausführungsprotokoll dokumentiert.
