"""Select one daily slot and compare recent organic Reels without storing metrics."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from statistics import median

IST = timezone(timedelta(hours=5, minutes=30))
SLOTS = (540, 780, 1230)
LOG = Path("reels.json")


def slot(day):
    # Move each weekday through all three slots over three weeks.
    return SLOTS[day.toordinal() % 3]


def due(now):
    local = now.astimezone(IST)
    target = slot(local.date())
    rows = json.loads(LOG.read_text())
    if rows and len(rows) % 5 in (0, 2, 4):
        last = rows[-1]
        if last.get("target_date") == local.date().isoformat() and last.get("target") in SLOTS:
            target = last["target"]
    return target <= local.hour*60 + local.minute < 1380


def record(mid, visual, lesson, target=None):
    rows = json.loads(LOG.read_text())
    tomorrow = datetime.now(IST).date()+timedelta(days=1)
    rows.append(dict(target_date=tomorrow.isoformat(), target=target, id=str(mid), visual=visual, lesson=lesson,
                     posted=datetime.now(IST).isoformat(timespec="seconds")))
    LOG.write_text(json.dumps(rows, indent=2)+"\n")


def rankings(rows, now, fetch):
    styles, times = {}, {}
    for row in rows[-45:]:
        stamp = datetime.fromisoformat(row["posted"]).astimezone(IST)
        if not timedelta(days=2) <= now-stamp <= timedelta(days=45):
            continue
        m = fetch(row["id"])
        if not {"reach","saved","shares","views"} <= m.keys():
            continue
        score = m["reach"] + 5*(m["saved"]+m["shares"])
        styles.setdefault(row["visual"], []).append(score)
        minutes = stamp.hour*60+stamp.minute
        nearest = min(SLOTS, key=lambda minute: abs(minute-minutes))
        if abs(nearest-minutes) <= 60:
            times.setdefault(nearest, []).append(score)

    def rank(groups):
        return sorted((key for key in groups if len(groups[key]) >= 3),
                      key=lambda key: median(groups[key]), reverse=True)
    return rank(styles), rank(times)


def choose(default, visuals):
    import insights
    import requests
    try:
        rows = json.loads(LOG.read_text())
        if len(rows) < 30:
            return default, None
        styles, times = rankings(rows, datetime.now(IST), insights.metrics)
        if times:
            print(f"::notice::Leading IST slot {times[0]//60:02}:{times[0]%60:02}")
        target = times[0] if len(times) == len(SLOTS) else None
        if set(styles) == set(visuals) and len(rows) % 5 in (0,2,4):
            return next(s for s in styles if s != rows[-1]["visual"]), target
        return default, target
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, requests.RequestException):
        print("::warning::Insights unavailable, keeping style rotation")
    return default, None


if __name__ == "__main__":
    print("true" if due(datetime.now(IST)) else "false")
