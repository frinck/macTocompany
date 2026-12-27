#!/usr/bin/env python3
"""CLI and Python library for resolving MAC address OUIs to hardware vendors."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "mac_com.json"
_SEPARATOR_RE = re.compile(r"[:\-\.\s]+")
_HEX_RE = re.compile(r"^[0-9A-Fa-f]+$")


def load_database(db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, str]:
    """Load the OUI-to-vendor mapping from mac_com.json."""
    path = Path(db_path)
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(data).__name__}")
    return data


def normalize_oui(mac: str) -> str:
    """Normalize a MAC address or OUI prefix to 'XX-XX-XX' uppercase format.

    Accepts colon-separated (AA:BB:CC:DD:EE:FF), hyphen-separated
    (AA-BB-CC-DD-EE-FF), Cisco dot-separated (AABB.CCDD.EEFF), or bare hex
    (AABBCCDDEEFF / AABBCC) formats in uppercase or lowercase.
    """
    if not isinstance(mac, str):
        raise ValueError(f"MAC address must be a string, got {type(mac).__name__}")
    cleaned = _SEPARATOR_RE.sub("", mac.strip())
    if len(cleaned) not in (6, 12) or not _HEX_RE.match(cleaned):
        raise ValueError(f"Invalid MAC address or OUI prefix: {mac!r}")
    prefix = cleaned[:6].upper()
    return f"{prefix[0:2]}-{prefix[2:4]}-{prefix[4:6]}"


def lookup_vendor(
    mac: str,
    db: dict[str, str] | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> str | None:
    """Return the vendor/organization name for a MAC address or OUI, or None."""
    oui = normalize_oui(mac)
    database = db if db is not None else load_database(db_path)
    return database.get(oui)


def _iter_inputs(macs: Iterable[str], stdin: Iterable[str] | None) -> list[str]:
    items = [m.strip() for m in macs if m.strip() and m.strip() != "-"]
    use_stdin = "-" in macs or (not items and stdin is not None)
    if use_stdin and stdin is not None:
        for line in stdin:
            stripped = line.strip()
            if stripped:
                items.append(stripped)
    return items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mac_lookup.py",
        description="Resolve MAC addresses or OUI prefixes to vendor names using mac_com.json.",
    )
    parser.add_argument(
        "macs",
        nargs="*",
        help="One or more MAC addresses or OUI prefixes (reads stdin when omitted or '-' is given).",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the OUI JSON database (default: mac_com.json next to this script).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output lookup results as JSON.",
    )

    args = parser.parse_args(argv)
    stdin_stream = None if sys.stdin.isatty() else sys.stdin
    inputs = _iter_inputs(args.macs, stdin_stream)

    if not inputs:
        parser.print_help(sys.stderr)
        return 2

    db = load_database(args.db)
    results: list[dict[str, object]] = []
    has_invalid = False

    for raw in inputs:
        try:
            oui = normalize_oui(raw)
            vendor = lookup_vendor(raw, db=db)
            results.append(
                {
                    "input": raw,
                    "oui": oui,
                    "vendor": vendor,
                    "found": vendor is not None,
                }
            )
        except ValueError as exc:
            has_invalid = True
            results.append(
                {
                    "input": raw,
                    "oui": None,
                    "vendor": None,
                    "found": False,
                    "error": str(exc),
                }
            )

    if args.as_json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for item in results:
            if "error" in item:
                print(f"{item['input']}\tINVALID\t{item['error']}")
            elif item["found"]:
                print(f"{item['input']}\t{item['oui']}\t{item['vendor']}")
            else:
                print(f"{item['input']}\t{item['oui']}\tUnknown vendor")

    return 1 if has_invalid else 0


if __name__ == "__main__":
    raise SystemExit(main())
