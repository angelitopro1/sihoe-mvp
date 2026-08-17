"""CSV event logger reserved for final authorization events."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path


def log_authorization(path: Path, protocol: str, state: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if write_header:
            writer.writerow(("timestamp", "protocol", "state"))
        writer.writerow((datetime.now(timezone.utc).isoformat(), protocol, state))

