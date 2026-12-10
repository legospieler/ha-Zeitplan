"""Central catalogue of Christian, Islamic and custom seasonal days."""
from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from math import ceil, floor
from typing import Any

ISLAMIC_CONVENTIONS = ("umm_al_qura", "diyanet", "tabular")
DEFAULT_SEASON_SETTINGS: dict[str, Any] = {
    "christian_enabled": True,
    "islamic_enabled": False,
    "german_enabled": False,
    "islamic_convention": "umm_al_qura",
    "islamic_offset": 0,
}

# Christian calendar days. Easter Sunday is a protected calculation base.
DEFAULT_SEASON_DAYS: list[dict[str, Any]] = [
    {"id":"easter_sunday","name":"Ostersonntag (Berechnungsgrundlage)","kind":"easter_offset","offset":0,"calendar":"christian","protected":True},
    {"id":"good_friday","name":"Karfreitag","kind":"easter_offset","offset":-2,"calendar":"christian"},
    {"id":"maundy_thursday","name":"Gründonnerstag","kind":"easter_offset","offset":-3,"calendar":"christian"},
    {"id":"easter_monday","name":"Ostermontag","kind":"easter_offset","offset":1,"calendar":"christian"},
    {"id":"ascension_day","name":"Christi Himmelfahrt","kind":"easter_offset","offset":39,"calendar":"christian"},
    {"id":"pentecost_sunday","name":"Pfingstsonntag","kind":"easter_offset","offset":49,"calendar":"christian"},
    {"id":"pentecost_monday","name":"Pfingstmontag","kind":"easter_offset","offset":50,"calendar":"christian"},
    {"id":"corpus_christi","name":"Fronleichnam","kind":"easter_offset","offset":60,"calendar":"christian"},
    {"id":"ash_wednesday","name":"Aschermittwoch","kind":"easter_offset","offset":-46,"calendar":"christian"},
    {"id":"rose_monday","name":"Rosenmontag","kind":"easter_offset","offset":-48,"calendar":"christian"},
    {"id":"weiberfastnacht","name":"Weiberfastnacht","kind":"easter_offset","offset":-52,"calendar":"christian"},
    {"id":"first_advent","name":"1. Advent","kind":"advent_offset","offset":0,"calendar":"christian"},
    {"id":"second_advent","name":"2. Advent","kind":"advent_offset","offset":7,"calendar":"christian"},
    {"id":"third_advent","name":"3. Advent","kind":"advent_offset","offset":14,"calendar":"christian"},
    {"id":"fourth_advent","name":"4. Advent","kind":"advent_offset","offset":21,"calendar":"christian"},
    {"id":"penitence_day","name":"Buß- und Bettag","kind":"weekday_before","month":11,"day":23,"weekday":2,"calendar":"christian"},
    {"id":"volkstrauertag","name":"Volkstrauertag","kind":"advent_offset","offset":-14,"calendar":"christian"},
    {"id":"totensonntag","name":"Totensonntag / Ewigkeitssonntag","kind":"advent_offset","offset":-7,"calendar":"christian"},
    {"id":"christmas_eve","name":"Heiligabend","kind":"fixed","month":12,"day":24,"calendar":"christian"},
    {"id":"new_year","name":"Neujahr","kind":"fixed","month":1,"day":1,"calendar":"christian"},
    {"id":"epiphany","name":"Heilige Drei Könige","kind":"fixed","month":1,"day":6,"calendar":"christian"},
    {"id":"mothers_day","name":"Muttertag","kind":"weekday_nth","month":5,"weekday":6,"occurrence":2,"calendar":"christian"},
    {"id":"dst_summer","name":"Beginn Sommerzeit","kind":"weekday_nth","month":3,"weekday":6,"occurrence":-1,"calendar":"christian"},
    {"id":"dst_winter","name":"Beginn Winterzeit","kind":"weekday_nth","month":10,"weekday":6,"occurrence":-1,"calendar":"christian"},
]

# Nationwide non-religious statutory public holidays in Germany.
DEFAULT_GERMAN_SEASON_DAYS: list[dict[str, Any]] = [
    {"id":"german_labor_day","name":"Tag der Arbeit","kind":"fixed","month":5,"day":1,"calendar":"german"},
    {"id":"german_unity_day","name":"Tag der Deutschen Einheit","kind":"fixed","month":10,"day":3,"calendar":"german"},
]

# Commonly used Islamic dates. Some observances (especially Laylat al-Qadr
# and Mawlid) differ between communities; these are configurable catalogue
# entries, not a religious ruling.
DEFAULT_ISLAMIC_SEASON_DAYS: list[dict[str, Any]] = [
    {"id":"islamic_new_year","name":"Islamisches Neujahr","kind":"hijri_date","hijri_month":1,"hijri_day":1,"calendar":"islamic"},
    {"id":"ashura","name":"Aschura","kind":"hijri_date","hijri_month":1,"hijri_day":10,"calendar":"islamic"},
    {"id":"mawlid","name":"Mawlid an-Nabi","kind":"hijri_date","hijri_month":3,"hijri_day":12,"calendar":"islamic"},
    {"id":"isra_miraj","name":"Isra und Miʿradsch","kind":"hijri_date","hijri_month":7,"hijri_day":27,"calendar":"islamic"},
    {"id":"mid_shaban","name":"Nacht zur Mitte des Schaʿban","kind":"hijri_date","hijri_month":8,"hijri_day":15,"calendar":"islamic"},
    {"id":"ramadan_start","name":"Beginn Ramadan","kind":"hijri_date","hijri_month":9,"hijri_day":1,"calendar":"islamic"},
    {"id":"laylat_al_qadr","name":"Laylat al-Qadr (27. Ramadan)","kind":"hijri_date","hijri_month":9,"hijri_day":27,"calendar":"islamic"},
    {"id":"eid_al_fitr","name":"Eid al-Fitr (Zuckerfest)","kind":"hijri_date","hijri_month":10,"hijri_day":1,"calendar":"islamic"},
    {"id":"arafah","name":"Tag von Arafat","kind":"hijri_date","hijri_month":12,"hijri_day":9,"calendar":"islamic"},
    {"id":"eid_al_adha","name":"Eid al-Adha (Opferfest)","kind":"hijri_date","hijri_month":12,"hijri_day":10,"calendar":"islamic"},
]


def normalize_season_settings(value: dict[str, Any] | None) -> dict[str, Any]:
    settings = dict(DEFAULT_SEASON_SETTINGS)
    if isinstance(value, dict):
        settings.update(value)
    settings["christian_enabled"] = bool(settings.get("christian_enabled", True))
    settings["islamic_enabled"] = bool(settings.get("islamic_enabled", False))
    settings["german_enabled"] = bool(settings.get("german_enabled", False))
    convention = str(settings.get("islamic_convention", "umm_al_qura"))
    if convention not in ISLAMIC_CONVENTIONS:
        convention = "umm_al_qura"
    settings["islamic_convention"] = convention
    try:
        offset = int(settings.get("islamic_offset", 0))
    except (TypeError, ValueError):
        offset = 0
    settings["islamic_offset"] = max(-2, min(2, offset))
    return settings


def validate_season_day(item: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ValueError("Saisonaler Tag muss ein Objekt sein")
    ident = str(item.get("id", "")).strip().lower()
    if not ident or len(ident) > 48 or not ident.replace("_", "").isalnum():
        raise ValueError("Ungültige Kennung")
    name = str(item.get("name", "")).strip()
    if not name or len(name) > 80:
        raise ValueError("Bitte einen Namen mit maximal 80 Zeichen angeben")
    kind = item.get("kind")
    calendar = str(item.get("calendar", "christian"))
    if calendar not in ("christian", "islamic", "german", "custom"):
        raise ValueError("Unbekannter Kalender")
    if kind == "hijri_date":
        month, day = int(item.get("hijri_month", 1)), int(item.get("hijri_day", 1))
        if month not in range(1, 13) or day not in range(1, 31):
            raise ValueError("Ungültiges islamisches Datum")
        return {"id":ident,"name":name,"kind":kind,"hijri_month":month,"hijri_day":day,"calendar":"islamic"}
    if kind not in ("easter_offset", "advent_offset", "fixed", "weekday_nth", "weekday_before", "weekday_after"):
        raise ValueError("Unbekannte Berechnungsart")
    result: dict[str, Any] = {"id":ident,"name":name,"kind":kind,"calendar":calendar}
    if kind in ("easter_offset", "advent_offset"):
        offset = int(item.get("offset", 0))
        if not -366 <= offset <= 366:
            raise ValueError("Tagesverschiebung muss zwischen -366 und +366 Tagen liegen")
        result["offset"] = offset
    elif kind == "fixed":
        month, day = int(item.get("month", 1)), int(item.get("day", 1))
        date(2024, month, day)
        result.update(month=month, day=day)
    elif kind == "weekday_nth":
        month, weekday, occurrence = int(item.get("month", 1)), int(item.get("weekday", 0)), int(item.get("occurrence", 1))
        if not 1 <= month <= 12 or weekday not in range(7) or occurrence not in (-1, 1, 2, 3, 4, 5):
            raise ValueError("Ungültige Wochentagsregel")
        result.update(month=month, weekday=weekday, occurrence=occurrence)
    else:
        month, day, weekday = int(item.get("month", 1)), int(item.get("day", 1)), int(item.get("weekday", 0))
        date(2024, month, day)
        if weekday not in range(7):
            raise ValueError("Ungültiger Wochentag")
        result.update(month=month, day=day, weekday=weekday)
    return result


def _easter(year: int) -> date:
    a=year%19; b,c=divmod(year,100); d,e=divmod(b,4); f=(b+8)//25; g=(b-f+1)//3
    h=(19*a+b-d-g+15)%30; i,k=divmod(c,4); l=(32+2*e+2*i-h-k)%7
    m=(a+11*h+22*l)//451; month=(h+l-7*m+114)//31; day=(h+l-7*m+114)%31+1
    return date(year,month,day)


def _first_advent(year: int) -> date:
    dec3=date(year,12,3)
    return dec3-timedelta(days=(dec3.weekday()+1)%7)


def _tabular_hijri_to_gregorian(year: int, month: int, day: int) -> date:
    jd = day + ceil(29.5 * (month - 1)) + (year - 1) * 354 + floor((3 + 11 * year) / 30) + 1948439.5 - 1
    jd += 0.5
    z = int(jd); fraction = jd - z
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - int(alpha / 4)
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day_value = b - d - int(30.6001 * e) + fraction
    greg_month = e - 1 if e < 14 else e - 13
    greg_year = c - 4716 if greg_month > 2 else c - 4715
    return date(greg_year, greg_month, int(day_value))


def _hijri_to_gregorian(year: int, month: int, day: int, settings: dict[str, Any]) -> date:
    convention = settings.get("islamic_convention", "umm_al_qura")
    if convention == "tabular":
        result = _tabular_hijri_to_gregorian(year, month, day)
    else:
        try:
            from hijridate import Hijri
            result = Hijri(year, month, day).to_gregorian()
            result = date(result.year, result.month, result.day)
        except (ImportError, ValueError, OverflowError) as err:
            raise ValueError(f"Islamischer Kalender konnte nicht berechnet werden: {err}") from err
        # Diyanet dates are based on astronomical criteria and may differ from
        # Umm al-Qura. The selected correction is an explicit user adjustment,
        # not a claim that both official calendars are identical.
    return result + timedelta(days=int(settings.get("islamic_offset", 0)))


def season_day_date(item: dict[str, Any], year: int, settings: dict[str, Any] | None = None) -> date:
    entry=validate_season_day(item)
    kind=entry["kind"]
    if kind=="easter_offset":
        return _easter(year)+timedelta(days=entry["offset"])
    if kind=="advent_offset":
        return _first_advent(year)+timedelta(days=entry["offset"])
    if kind=="fixed":
        return date(year,entry["month"],entry["day"])
    if kind=="weekday_nth":
        month,weekday,occ=entry["month"],entry["weekday"],entry["occurrence"]
        if occ==-1:
            last=date(year,month,monthrange(year,month)[1])
            return last-timedelta(days=(last.weekday()-weekday)%7)
        first=date(year,month,1)
        return first+timedelta(days=(weekday-first.weekday())%7+7*(occ-1))
    if kind in ("weekday_before", "weekday_after"):
        target=date(year,entry["month"],entry["day"])
        if kind == "weekday_before":
            return target-timedelta(days=(target.weekday()-entry["weekday"])%7 or 7)
        return target+timedelta(days=(entry["weekday"]-target.weekday())%7 or 7)
    settings = normalize_season_settings(settings)
    hijri_years = (year - 579, year - 578)
    candidates = [_hijri_to_gregorian(hy, entry["hijri_month"], entry["hijri_day"], settings) for hy in hijri_years]
    matches = [candidate for candidate in candidates if candidate.year == year]
    if not matches:
        # Some Islamic dates fall near the Gregorian year boundary.
        for hy in (year - 580, year - 581):
            candidate = _hijri_to_gregorian(hy, entry["hijri_month"], entry["hijri_day"], settings)
            if candidate.year == year:
                matches.append(candidate)
    if not matches:
        raise ValueError(f"Kein islamischer Termin für das gregorianische Jahr {year} gefunden")
    return matches[0]


def normalize_season_days(items: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if items is None:
        return [dict(item) for item in DEFAULT_SEASON_DAYS + DEFAULT_ISLAMIC_SEASON_DAYS]
    result=[]
    seen=set()
    for raw in items:
        item=validate_season_day(raw)
        if item["id"] in seen:
            raise ValueError("Kennungen müssen eindeutig sein")
        seen.add(item["id"])
        if item["id"]=="easter_sunday":
            item["protected"]=True
        result.append(item)
    if "easter_sunday" not in seen:
        result.insert(0,dict(DEFAULT_SEASON_DAYS[0]))
    return result
