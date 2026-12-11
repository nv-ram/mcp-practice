"""Print a short summary of the structure of JSON and XML files.

Usage:
    python inspect_data.py file1.json file2.xml ...
    python inspect_data.py data/*.json data/*.xml

Uses only the Python standard library. Nothing is changed or sent anywhere.
"""

import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

MAX_DEPTH = 5        # how deep to describe nested structures
SAMPLE_CHARS = 1500  # how much of one sample record to print


def human_size(n):
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def truncate(text):
    if len(text) <= SAMPLE_CHARS:
        return text
    return text[:SAMPLE_CHARS] + "\n... (truncated)"


# ---------- JSON ----------

def describe_json(value, indent=0, depth=0):
    pad = "  " * indent
    if depth >= MAX_DEPTH:
        print(f"{pad}...")
        return
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                label = "object" if isinstance(child, dict) else f"list[{len(child)}]"
                print(f"{pad}{key}: {label}")
                describe_json(child, indent + 1, depth + 1)
            else:
                print(f"{pad}{key}: {type(child).__name__}  e.g. {child!r:.60}")
    elif isinstance(value, list):
        if not value:
            print(f"{pad}(empty list)")
            return
        # Collect every key seen across the first 200 items, in case records differ.
        if all(isinstance(item, dict) for item in value[:200]):
            keys = Counter()
            for item in value[:200]:
                keys.update(item.keys())
            sampled = min(len(value), 200)
            missing = [k for k, c in keys.items() if c < sampled]
            if missing:
                print(f"{pad}(some records lack: {', '.join(missing)})")
        print(f"{pad}[each item, based on the first one]:")
        describe_json(value[0], indent + 1, depth + 1)
    else:
        print(f"{pad}{type(value).__name__}  e.g. {value!r:.60}")


def inspect_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        # Maybe JSON Lines: one JSON object per line.
        with open(path, encoding="utf-8") as f:
            lines = [line for line in f if line.strip()]
        try:
            data = [json.loads(line) for line in lines[:200]]
        except json.JSONDecodeError as e:
            print(f"  Could not parse as JSON or JSON Lines: {e}")
            return
        print(f"  Format: JSON Lines ({len(lines):,} lines)")
    else:
        if isinstance(data, list):
            print(f"  Format: JSON list with {len(data):,} items")
        else:
            print(f"  Format: JSON object with keys: {', '.join(list(data)[:20])}")

    print("  Structure:")
    describe_json(data, indent=2)

    sample = data
    if isinstance(data, dict):
        # Show the first list found inside, since that is usually the records.
        for key, child in data.items():
            if isinstance(child, list) and child:
                print(f"  (records appear to live under '{key}', {len(child):,} items)")
                sample = child
                break
    if isinstance(sample, list) and sample:
        sample = sample[0]
    print("  Sample record:")
    print(truncate(json.dumps(sample, indent=2, ensure_ascii=False)))


# ---------- XML ----------

def inspect_xml(path):
    path_counts = Counter()
    attrs_by_path = {}
    stack = []
    root_tag = None
    first_record = None

    try:
        context = ET.iterparse(path, events=("start", "end"))
        for event, elem in context:
            if event == "start":
                stack.append(elem.tag)
                if root_tag is None:
                    root_tag = elem.tag
                    root = elem
                if len(stack) <= MAX_DEPTH + 1:
                    p = "/".join(stack)
                    path_counts[p] += 1
                    if elem.attrib:
                        attrs_by_path.setdefault(p, set()).update(elem.attrib)
            else:
                if len(stack) == 2:  # a direct child of the root ended
                    if first_record is None:
                        first_record = ET.tostring(elem, encoding="unicode")
                    root.clear()  # free memory on large files
                stack.pop()
    except ET.ParseError as e:
        print(f"  Could not parse XML: {e}")
        return

    print(f"  Root element: <{root_tag}>")
    print("  Element paths (count):")
    for p, count in path_counts.items():
        depth = p.count("/")
        name = p.split("/")[-1]
        attrs = attrs_by_path.get(p)
        attr_text = f"  attributes: {', '.join(sorted(attrs))}" if attrs else ""
        print(f"    {'  ' * depth}<{name}> x{count:,}{attr_text}")
    if first_record:
        print("  Sample record (first child of root):")
        print(truncate(first_record.strip()))


# ---------- main ----------

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for path in sys.argv[1:]:
        print("=" * 70)
        print(f"{path}  ({human_size(os.path.getsize(path))})")
        lower = path.lower()
        if lower.endswith((".json", ".jsonl", ".ndjson")):
            inspect_json(path)
        elif lower.endswith(".xml"):
            inspect_xml(path)
        else:
            print("  Skipped: not a .json or .xml file")
    print("=" * 70)


if __name__ == "__main__":
    main()
