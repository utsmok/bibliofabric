"""Read the nightly JUFO dump zip: every channel, offline, no API calls.

Download https://jufo-rest.csc.fi/v1.1/massa.json.zip first (about 4 MB,
about 43,000 channels). The database is maintained by the Publication
Forum and the upstream pages name no data license.

Run: uv run python packages/bibliofabric/examples/jufo/read_dump.py massa.json.zip
"""

import sys
from collections import Counter

from bibliofabric.jufo import iter_dump_records


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: read_dump.py <massa.json.zip>")
    types: Counter[str] = Counter()
    levels: Counter[int] = Counter()
    total = 0
    for channel in iter_dump_records(args[0]):
        total += 1
        types[channel.type] += 1
        if channel.level is not None:
            levels[channel.level] += 1
    print(f"{total} channels")
    print("by type:")
    for type_name, count in types.most_common():
        print(f"  {type_name}: {count}")
    print("by level:", dict(sorted(levels.items())))


if __name__ == "__main__":
    main()
