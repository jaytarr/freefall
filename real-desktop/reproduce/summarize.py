from pathlib import Path
import sys
import textwrap
import json

directory, phase, label, scope = sys.argv[1:]
path = Path(directory)
events = []
for line in (path / "wire.jsonl").read_text().splitlines():
    record = json.loads(line)
    if record.get("phase"):
        events = []
    else:
        events.append(record)
typed = [(r["direction"], r["event"]["type"], r["event"]["data"]) for r in events]
done = [data for direction, kind, data in typed if direction == "brain" and kind == "task.updated" and data.get("state") == "done"]
if len(done) != 1:
    raise RuntimeError(f"expected one completed task for {phase}, got {len(done)}")
notes = done[0].get("notes") or []
text = "\n".join(notes)
rows = [el for direction, kind, data in typed if direction == "client" and kind == "ax.elements" for el in data.get("elements", [])]
titles = sorted({row.get("title") for row in rows if row.get("title") in {"CONTRIBUTING.md", "SECURITY.md"}})
if phase == "before":
    assert "SECURITY.md" in text, text
else:
    assert titles == ["CONTRIBUTING.md"], titles
    assert "CONTRIBUTING.md" in text and "SECURITY.md" not in text, text
assert not any(p in text for p in ("/home/", "/run/user/", "~/Documents/")), text
result = {"phase": phase, "accessibility_titles": titles, "planner_answer": notes, "task_state": done[0]["state"]}
(path / f"{phase}-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
lines = [label, scope, "", "AT-SPI document titles: " + (", ".join(titles) or "(none in this run)"), "", "Real planner response:"]
for note in notes:
    lines.extend(textwrap.wrap(note, 96))
(path / "stage").write_text("\n".join(lines) + "\n")
