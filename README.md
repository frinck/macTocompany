# macTocompany

[![CI](https://github.com/frinck/macTocompany/actions/workflows/ci.yml/badge.svg)](https://github.com/frinck/macTocompany/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A lightweight utility that resolves MAC address OUI prefixes to hardware manufacturer and organization details, helping network engineers and security analysts quickly enrich asset inventories and log data.

## Use Cases

- Enriching network scan results and DHCP/ARP logs with vendor context
- Identifying unknown or unauthorized devices during security operations and triage

## Quick Start

Requires Python 3.11+ (standard library only, no external dependencies).

### CLI Usage

```bash
# Look up one or more MAC addresses or OUI prefixes (colon, hyphen, dot, or bare hex)
python3 mac_lookup.py 00:22:72:11:22:33 608b.0e12.3456 f4bd9e

# Output structured JSON
python3 mac_lookup.py --json 00:22:72:11:22:33 98-E7-43

# Pipe MAC addresses via stdin
printf "00:22:72:aa:bb:cc\n60:8b:0e:11:22:33\n" | python3 mac_lookup.py
```

### Python API

```python
from mac_lookup import load_database, lookup_vendor, normalize_oui

db = load_database()
print(normalize_oui("60:8b:0e:12:34:56"))  # "60-8B-0E"
print(lookup_vendor("60:8b:0e:12:34:56", db=db))  # "Apple, Inc."
```

## Running Tests

```bash
python3 -m unittest discover -v
```

## License

Released under the [MIT License](LICENSE).
