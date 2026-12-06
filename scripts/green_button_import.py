#!/usr/bin/env python3
"""Import utility smart-meter history (Green Button / ESPI XML) into Home Assistant.

Many utilities let you download "Green Button" usage as an Atom/ESPI XML file.
This script converts the hourly readings (watt-hours) into cumulative kWh
statistics and back-fills them into the recorder so the Energy dashboard shows
history from before a local energy bridge was installed.

    export HA_URL=https://your-instance.example.com
    export HA_TOKEN=<long-lived access token>
    python green_button_import.py usage.xml --statistic-id sensor.home_energy --dry-run
    python green_button_import.py usage.xml --statistic-id sensor.home_energy

Options:
  --start-sum   kWh value the cumulative sum should start from (default 0). Use it
                to line the imported history up with an existing live total.
  --before ISO  only import readings that start before this ISO timestamp, so the
                import ends where live data begins (avoids double counting).
  --dry-run     parse and print a summary without touching Home Assistant.

The XML export is personal data: keep it out of git (see .gitignore).
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone

NS = {"e": "http://naesb.org/espi"}


def read_hourly_wh(path: str) -> dict:
    """Return {hour_start_utc: watt_hours} from an ESPI file (sums sub-hour readings)."""
    root = ET.parse(path).getroot()
    mult = 0
    for node in root.iter("{http://naesb.org/espi}powerOfTenMultiplier"):
        mult = int(node.text)
        break
    hours = defaultdict(float)
    for rd in root.iter("{http://naesb.org/espi}IntervalReading"):
        duration = int(rd.find("e:timePeriod/e:duration", NS).text)
        start = int(rd.find("e:timePeriod/e:start", NS).text)
        value = float(rd.find("e:value", NS).text) * (10 ** mult)
        if duration > 3600:  # skip daily/monthly roll-ups; keep hourly or finer
            continue
        hour = start - (start % 3600)
        hours[datetime.fromtimestamp(hour, tz=timezone.utc)] += value
    return dict(sorted(hours.items()))


def build_rows(hourly_wh: dict, start_sum: float = 0.0, before: datetime | None = None):
    rows, total = [], start_sum
    for hour, wh in hourly_wh.items():
        if before and hour >= before:
            break
        total += wh / 1000.0
        rows.append({"start": hour.isoformat(), "state": round(total, 4), "sum": round(total, 4)})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xml_file")
    ap.add_argument("--statistic-id", default="sensor.home_energy")
    ap.add_argument("--start-sum", type=float, default=0.0)
    ap.add_argument("--before", help="ISO timestamp, e.g. 2026-11-01T00:00:00+00:00")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    before = datetime.fromisoformat(args.before) if args.before else None
    rows = build_rows(read_hourly_wh(args.xml_file), args.start_sum, before)
    if not rows:
        print("no readings found", file=sys.stderr)
        return 1
    print(f"{len(rows)} hourly rows, {rows[0]['start']} -> {rows[-1]['start']}, final sum {rows[-1]['sum']} kWh")
    if args.dry_run:
        return 0

    from ha_ws import call

    meta = {
        "source": "recorder",
        "statistic_id": args.statistic_id,
        "name": None,
        "unit_of_measurement": "kWh",
        "has_mean": False,
        "has_sum": True,
    }
    CHUNK = 2000
    for i in range(0, len(rows), CHUNK):
        out = call([{"type": "recorder/import_statistics", "metadata": meta, "stats": rows[i:i + CHUNK]}])
        if not out or not out[0].get("success"):
            print("import failed", out, file=sys.stderr)
            return 2
    print("imported")
    return 0


if __name__ == "__main__":
    sys.exit(main())
