# Verbindliches Begriffsverzeichnis

Dieses Verzeichnis ist die maßgebliche Quelle für die deutschsprachige Benutzeroberfläche von ha-Zeitplan. Neue sichtbare Texte und Übersetzungen müssen diese Begriffe verwenden. Technische Kennungen werden davon getrennt behandelt und nicht aus Anzeigetexten abgeleitet.

## Freigegebene deutsche Begriffe

| Kennung | Deutscher Begriff | Bedeutung / Verwendung | Englischer Vorschlag (Entwurf) |
|---|---|---|---|
| `schedule` | Zeitplan | Vollständige Konfiguration aus Wiederholung, Zeit, Bedingungen und Aktionen. | Schedule |
| `series` | Serie | Gesamtheit der aus einem Zeitplan erzeugten Termine. | Series |
| `occurrence` | Termin | Ein konkreter Ausführungstermin innerhalb einer Serie. | Occurrence |
| `single_occurrence` | Einzeltermin | Ein einzelner Termin, der unabhängig behandelt werden kann. | Individual occurrence |
| `skip_occurrence` | Aussetzen | Einen einzelnen Termin überspringen, ohne den Zeitplan oder die übrige Serie zu verändern. | Skip |
| `restore_occurrence` | Wieder aktivieren | Das Aussetzen eines einzelnen Termins rückgängig machen. | Reactivate |
| `overview` | Übersicht | Zentrale Übersichtsansicht. | Overview |
| `calendar` | Kalender | Zentrale Kalenderansicht. | Calendar |
| `execution_log` | Ausführungsprotokoll | Protokoll vergangener Prüfungen und Ausführungen. | Execution log |
| `execution_paused` | Ausführung angehalten | Sicherheitszustand, in dem geplante Ausführungen angehalten sind. | Execution paused |
| `current_condition_check` | Aktuelle Bedingungsprüfung | Prüfung der aktuellen Bedingungen, ohne dadurch Aktionen auszuführen. | Current condition check |
| `device_tracker` | Geräte-Tracker | Sichtbare Bezeichnung für Home-Assistant-Entitäten der Domain `device_tracker`. | Device tracker |
| `vacation_mode` | Urlaubsmodus | Zentraler Status zur Berücksichtigung von Urlaubszeiten. | Vacation mode |
| `time_offset` | Zeitverschiebung | Verschiebung einer Zeit relativ zu einem Bezugsereignis. | Time offset |
| `season_calendar` | Saisonkalender | Übersicht der saisonalen Tage. | Seasonal calendar |
| `seasonal_day` | Saisonaler Tag | Einzelner benannter Tag im Saisonkalender. | Seasonal day |
| `target_entity` | Zielentität | Home-Assistant-Entität, auf die eine Zeitplanaktion wirkt. | Target entity |
| `condition_entity` | Bedingungsentität | Home-Assistant-Entität, deren Zustand für eine Bedingung ausgewertet wird. | Condition entity |
| `all_groups` | Alle Gruppen | Filterauswahl für sämtliche Gruppen. | All groups |
| `single_group` | Einzelne Gruppe | Auswahl einer bestimmten Gruppe. | Single group |
| `ungrouped` | Ohne Gruppe | Eintrag ohne Gruppenzuordnung. | Ungrouped |
| `show_all_entities` | Alle Entitäten anzeigen | Explizite Auswahl zur Anzeige sämtlicher Entitäten. | Show all entities |

## Verbindliche Regeln

1. Die Spalte **Deutscher Begriff** enthält freigegebene UI-Terminologie und darf nicht ohne ausdrückliche Entscheidung geändert werden.
2. Englische Begriffe sind zunächst Übersetzungsvorschläge. Sie sind nicht als endgültig freigegeben zu behandeln.
3. Übersetzungsschlüssel sind sprachneutrale, stabile Kennungen. Sie dürfen nicht aus deutschen oder englischen Anzeigetexten gebildet werden.
4. Home-Assistant-Kennungen wie Entity-IDs, Unique-IDs, WebSocket-Nachrichtentypen, Datenfelder, Service-Namen, CSS-Klassen und Element-IDs bleiben unverändert.
5. Namen, Beschreibungen und Inhalte, die Benutzer selbst eingeben (z. B. Zeitplannamen und Gruppennamen), werden nicht übersetzt.
6. Historische Protokolleinträge behalten ihren gespeicherten Wortlaut. Neue Übersetzungen dürfen gespeicherte Historie nicht nachträglich umschreiben.
7. Bei neuen UI-Texten zuerst einen passenden vorhandenen Begriff und Schlüssel verwenden. Neue Begriffe vor ihrer Verwendung in dieses Verzeichnis aufnehmen.
