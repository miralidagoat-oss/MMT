#!/usr/bin/env python3
"""The six reminder times of the README as a calendar file (.ics) with alarms, Pacific time, without the holidays.

usage: python3 -I r64_reminders.py OUT.ics [FIRST_DAY LAST_DAY]      (default 2026-12-23 to 2027-06-30)

A session is named by its trading day; its evening is the calendar day before. The days follow holidays.py, the same rule as the indicator:
on a half day only the overnight trade is left (closed at 6:30 AM), on Good Friday, Christmas and New Year's Day there is no session at all."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import holidays as H  # noqa: E402

TZ = "America/Los_Angeles"
ZONE = """BEGIN:VTIMEZONE
TZID:America/Los_Angeles
BEGIN:DAYLIGHT
TZOFFSETFROM:-0800
TZOFFSETTO:-0700
TZNAME:PDT
DTSTART:20070311T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0700
TZOFFSETTO:-0800
TZNAME:PST
DTSTART:20071104T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE"""
EVENING, ALL, FULL = "evening before", "every session", "full sessions only"
# name, which days, alarm, trade time, title, what to do
TIMES = [
    ("overnight", EVENING, (15, 8), (15, 10), "3:10 PM: overnight trade, if your panel shows one",
     "Look at the chart of every account. Take it only where the panel shows BUY or SELL, with the size and stop it shows. Late? Up to an hour is fine: market price, "
     "stop and target measured from your own fill."),
    ("close-overnight", ALL, (6, 28), (6, 30), "6:30 AM: close the overnight trade",
     "Close it at the market price at 6:30 if it is still open."),
    ("drive", FULL, (6, 33), (6, 35), "6:35 AM: the drive, if your panel shows one",
     "Take it only where the panel shows it, with the size and stop it shows. Late? Up to 15 minutes: market price, stop and target measured from your own fill. After half an hour: skip it."),
    ("first-hour", FULL, (7, 28), (7, 30), "7:30 AM: first-hour orders (funded only)",
     "Only if the panel shows them. Have them ready and send them at 7:30 sharp: a third of these trades fire within 5 minutes. Late? Up to 15 minutes: "
     "if a level has already gone, take that side at the market price, stop and target measured from your own fill."),
    ("cancel-first-hour", FULL, (9, 58), (10, 0), "10:00 AM: cancel first-hour orders that have not filled",
     "Cancel only the orders to get in. An open trade keeps its stop and target."),
    ("close-all", FULL, (12, 58), (13, 0), "1:00 PM: close everything",
     "Close every open trade at the market price and cancel what is left. Lucid wants everything closed by 1:45 PM."),
]


def easter(y):
    """Gregorian Easter Sunday (the same computus as the indicator)"""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    w = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    q = h + w - 7 * ((a + 11 * h + 22 * w) // 451) + 114
    return dt.date(y, q // 31, q % 31 + 1)


def closed(d):
    """no session: weekends, Christmas (its observed day), New Year's Day (moved only from a Sunday), Good Friday without a jobs report"""
    if d.weekday() > 4 or d == H.observed(dt.date(d.year, 12, 25)):
        return True
    new = dt.date(d.year, 1, 1)
    if d == new or (new.weekday() == 6 and d == new + dt.timedelta(days=1)):
        return True
    return d == easter(d.year) - dt.timedelta(days=2) and d.day > 7


def fold(line):
    out = []
    while len(line) > 74:
        out.append(line[:74])
        line = " " + line[74:]
    return out + [line]


def text(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def build(first, last):
    days = [first + dt.timedelta(days=k) for k in range((last - first).days + 1)]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ONR Book//Trading reminders//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Trading reminders",
             f"X-WR-TIMEZONE:{TZ}"] + ZONE.split("\n")

    def event(uid, day, a, b, title, note, rule=()):
        at = lambda x: f"{day:%Y%m%d}T{x[0]:02d}{x[1]:02d}00"                                                       # noqa: E731
        return ["BEGIN:VEVENT", f"UID:{uid}-{first:%Y%m%d}@onr-book", f"DTSTAMP:{first:%Y%m%d}T000000Z", f"DTSTART;TZID={TZ}:{at(a)}", f"DTEND;TZID={TZ}:{at(b)}", *rule,
                f"SUMMARY:{text(title)}", f"DESCRIPTION:{text(note)}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{text(title)}", "TRIGGER:PT0S", "END:VALARM", "END:VEVENT"]

    for name, which, a, b, title, note in TIMES:
        step = dt.timedelta(days=1 if which == EVENING else 0)
        week = (6, 0, 1, 2, 3) if which == EVENING else (0, 1, 2, 3, 4)
        end = last - step                                        # the last evening belongs to the last session: nothing opens without its closing reminder
        on = [d for d in days if d.weekday() in week and d <= end]
        ok = lambda d: not closed(d + step) and not (which == FULL and H.half_day(d))                               # noqa: E731
        assert ok(on[0])
        off = [d for d in on if not ok(d)]
        rule = ["RRULE:FREQ=WEEKLY;BYDAY=" + ",".join(("MO", "TU", "WE", "TH", "FR", "SA", "SU")[w] for w in week) + f";UNTIL={end + dt.timedelta(days=1):%Y%m%d}T065959Z"]
        rule += [f"EXDATE;TZID={TZ}:" + ",".join(f"{d:%Y%m%d}T{a[0]:02d}{a[1]:02d}00" for d in off)] if off else []
        lines += event(name, on[0], a, b, title, note, rule)
    lines += event("end", last, (12, 0), (12, 5), "Trading reminders end today: make a new file", "The holidays in this file are only right up to today.")
    return "\r\n".join(x for y in lines + ["END:VCALENDAR"] for x in fold(y)) + "\r\n"


if __name__ == "__main__":
    first, last = (dt.date.fromisoformat(x) for x in (sys.argv[2:4] if len(sys.argv) > 3 else ("2026-12-23", "2027-06-30")))
    s = build(first, last)
    assert s.isascii()
    open(sys.argv[1], "w", newline="").write(s)
    print(sys.argv[1], len(s), "bytes")
