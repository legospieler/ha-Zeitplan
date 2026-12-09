# Mehrsprachigkeit und Übersetzungen

## Ziel

ha-Zeitplan verwendet die freigegebene deutsche Terminologie als verbindliche fachliche Grundlage. Übersetzungen bilden diese Bedeutung ab; sie verändern weder das Datenmodell noch technische Schnittstellen.

## Getrennte Übersetzungsebenen

- **Home-Assistant-Integration:** `strings.json` ist die englische Quellstruktur für native Home-Assistant-Texte. Sprachdateien liegen unter `translations/<sprache>.json`.
- **Lovelace-Karte:** Die Karte rendert eigene HTML-Oberflächen. Ihre Texte liegen separat unter `www/translations/<sprache>.json`; Home Assistant übersetzt diese selbst erzeugten Texte nicht automatisch.
- **Begriffsverzeichnis:** `docs/TERMINOLOGIE.md` ist die maßgebliche Quelle für freigegebene deutsche Fachbegriffe und dokumentiert englische Vorschläge als Entwurf.

## Regeln für Übersetzungsschlüssel

- Schlüssel sind stabil, sprachneutral und nach Funktion gruppiert, z. B. `navigation.overview` oder `schedule.new`.
- Schlüssel enthalten keine übersetzten Wörter und werden nicht anhand sichtbarer Texte gebildet.
- Jede Sprache verwendet dieselben Schlüssel und dieselbe Struktur.
- Fehlende Einträge fallen auf Englisch zurück; unbekannte Schlüssel müssen im Entwicklungs- und Testprozess auffallen.
- Platzhalter werden als benannte Parameter dokumentiert und in allen Sprachen beibehalten.
- Datums-, Uhrzeit- und Zahlenformate werden später anhand der Home-Assistant-Sprache bzw. Locale formatiert, nicht mit fest codierten deutschen Locale-Angaben.

## Umfang dieses Grundlagen-PRs

Dieser PR legt das Begriffsverzeichnis, die Dateistruktur und erste Übersetzungsressourcen an und ergänzt die technische Übersetzungsfunktion der Lovelace-Karte. Die Funktion lädt die Sprachdateien anhand der Home-Assistant-Sprache, verwendet Englisch als Fallback und unterstützt benannte Platzhalter. Die bestehenden hart codierten UI-Texte werden in diesem Schritt noch nicht ersetzt; ihre Umstellung erfolgt schrittweise in separaten, überprüfbaren Änderungen.

## Geplante Umsetzung

1. Native Integrationstexte und Entitäten auf Home-Assistant-Übersetzungen umstellen.
2. Übersetzungsfunktion in der Lovelace-Karte bereitstellen (Locale-Erkennung, Laden der JSON-Ressourcen, englischer Fallback und Platzhalter). Anschließend sichtbare Texte schrittweise auf Schlüssel umstellen.
3. Datums-, Uhrzeit-, Wochentags- und saisonale Bezeichnungen lokalisieren.
4. Backend-Fehler für neue Antworten strukturiert mit stabilen Fehlercodes und Parametern bereitstellen. Bereits gespeicherte Protokolleinträge bleiben unverändert.
5. Tests ergänzen, die Schlüsselgleichheit, Fallbacks, Locale-Verhalten und unveränderte technische Kennungen prüfen.

## Islamische Kalenderbezeichnungen

Die Benutzeroberfläche rund um den islamischen Kalender wird über Übersetzungsschlüssel lokalisiert. Die Namen der Hijri-Monate sowie die Bezeichnungen islamischer Termine und Feiertage bleiben dagegen in jeder Sprache unverändert. Sie werden als Kalender-/Fachdaten übernommen und nicht übersetzt.

## Freigabeprozess

Deutsche Begriffe werden nur nach ausdrücklicher Freigabe geändert. Englische Übersetzungen in diesem Grundlagenstand sind Vorschläge und können vor einer späteren Veröffentlichung fachlich überarbeitet werden.
