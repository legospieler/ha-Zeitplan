# Drittanbieter-Hinweise

ha-Zeitplan wird als eigenes Home-Assistant-Projekt unter **GNU AGPL-3.0-only** veröffentlicht. Diese Lizenz ändert nicht die Lizenzbedingungen eigenständiger Drittanbieter-Komponenten.

## Direkte Laufzeitabhängigkeit

### HijriDate 2.6.0

- **Paket:** `hijridate==2.6.0`
- **Verwendung:** Umrechnung zwischen gregorianischem und islamischem Kalender (Umm-al-Qura)
- **Urheber:** Mohammed Alshehri
- **Lizenz:** MIT License
- **Projekt:** https://github.com/dralshehri/hijridate
- **Version:** https://pypi.org/project/hijridate/2.6.0/
- **Lizenzdatei der verwendeten Version:** https://github.com/dralshehri/hijridate/blob/v2.6.0/LICENSE

Die Abhängigkeit wird von Home Assistant anhand der Paketangabe in `custom_components/zeitplan/manifest.json` installiert. Der Quellcode des Pakets wird nicht in diesem Repository vendort. HijriDate 2.6.0 weist laut Paketmetadaten keine weiteren Laufzeitabhängigkeiten aus.

Wortlaut der MIT-Lizenz aus HijriDate 2.6.0:

```text
MIT License

Copyright (c) Mohammed Alshehri

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Weitere Komponenten und Abgrenzung

- Die Integration verwendet Home-Assistant-Schnittstellen und Python-Standardbibliotheken. Home Assistant selbst ist eine eigenständige Plattform und wird nicht durch dieses Repository neu lizenziert.
- Die Lovelace-Oberfläche liegt als Projektdatei unter `custom_components/zeitplan/www/zeitplan-card.js` vor; in der Repository-Dateistruktur ist keine separat installierte JavaScript-Laufzeitbibliothek ausgewiesen.
- Für die Projektgrafiken unter `custom_components/zeitplan/brand/` und `brand.svg` ist in der aktuellen Repository-Dateistruktur keine externe Bibliothek oder Schriftart ausgewiesen.

Diese Übersicht bezieht sich auf die direkten Abhängigkeiten und Dateien des Repository-Stands, der mit dieser Dokumentation veröffentlicht wird. Vor Aufnahme weiterer Bibliotheken, Fonts, Bilder oder kopierter Codeabschnitte müssen Herkunft und Lizenz geprüft und dieser Hinweis aktualisiert werden.

**Stand der Prüfung:** 8. Dezember 2026.
