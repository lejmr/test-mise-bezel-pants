import argparse
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import TextIO

from wxconfig import Period, Settings, load
from wxcorrect import run_qc
from wxmodel import Variable
from wxstore import Store
from wxtransform import daily


def stations(store: Store, out: TextIO) -> int:
    counts = store.counts()
    for s in store.stations():
        values, newest = counts.get(s.id, (0, None))
        when = newest.strftime("%Y-%m-%d %H:%M") if newest else "-"
        print(f"{s.id}\t{s.name}\t{values}\t{when}", file=out)
    return 0


def summary(store: Store, station_id: str, days: int, out: TextIO, now: datetime) -> int:
    if station_id not in {s.id for s in store.stations()}:
        print(f"unknown station {station_id}", file=sys.stderr)
        return 2
    start = (now - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    for stat in daily(store.observations(station_id, start, corrected=True)):
        unit = stat.variable.unit
        total = f"\ttotal {stat.total:.1f} {unit}" if stat.variable is Variable.PRECIPITATION else ""
        line = f"{stat.day}\t{stat.variable.value}\t{stat.minimum:.1f}\t{stat.maximum:.1f}\t{stat.mean:.1f} {unit}"
        print(line + total, file=out)
    return 0


def prune(store: Store, retention: Period, out: TextIO, now: datetime) -> int:
    before = retention.before(now)
    print(f"deleted {store.prune(before)} readings older than {before:%Y-%m-%d}", file=out)
    return 0


def qc(store: Store, settings: Settings, station_id: str, out: TextIO) -> int:
    """QC of a station's whole series from a terminal, without the admin API; stored flags are not changed."""
    if station_id not in {s.id for s in store.stations()}:
        print(f"unknown station {station_id}", file=sys.stderr)
        return 2
    for flag in run_qc(store.observations(station_id), settings.qc):
        kinds = ",".join(flag.kinds)
        print(f"{flag.time:%Y-%m-%d %H:%M}\t{flag.variable.value}\t{flag.value:.1f}\t{kinds}", file=out)
    return 0


def main(argv: Sequence[str] | None = None, out: TextIO = sys.stdout, now: datetime | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wx")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stations", help="stations with their newest observation")
    s = commands.add_parser("summary", help="daily min, max and mean of a station")
    s.add_argument("station")
    s.add_argument("--days", type=int, default=7)
    commands.add_parser("prune", help="delete observations older than database.retention")
    q = commands.add_parser("qc", help="quality control of a station, printed")
    q.add_argument("station")
    args = parser.parse_args(argv)
    settings = load()
    store = Store.open(settings.database)
    try:
        if args.command == "stations":
            return stations(store, out)
        if args.command == "qc":
            return qc(store, settings, args.station, out)
        if args.command == "prune":
            return prune(store, settings.database.retention, out, now or datetime.now(UTC))
        return summary(store, args.station, args.days, out, now or datetime.now(UTC))
    finally:
        store.close()


if __name__ == "__main__":
    sys.exit(main())
