import argparse
from datetime import UTC, datetime, timedelta

from .generate import STATIONS, Faults, generate
from .send import send

parser = argparse.ArgumentParser(prog="simulator", description="Send synthetic observations to the ingest API.")
parser.add_argument("--url", default="http://127.0.0.1:8000")
parser.add_argument("--hours", type=int, default=48)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--spike-rate", type=float, default=0.01)
parser.add_argument("--flatlines", type=int, default=1)
args = parser.parse_args()

start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) - timedelta(hours=args.hours)
data = generate(start, args.hours, seed=args.seed, faults=Faults(args.spike_rate, args.flatlines))
print(f"sent {send(args.url, STATIONS, data)} readings of {len(STATIONS)} stations to {args.url}")
