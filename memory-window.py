"""
Memory sliding window manager for Hermes agents.
Call after every memory write. Maintains MEMORY.md at <=1800 chars
via FIFO front-trim + periodic archive snapshots.

Strategy:
  Phase 1: MEMORY.md grows to 1800 chars → archive full snapshot (#1)
  Phase 2: Each new char trims 1 char from front (oldest entry)
            When total trimmed reaches 1800 → archive current window (#N)
  Phase 3: Repeat Phase 2 indefinitely
"""

import json, os, sys
from datetime import datetime

HOME = os.path.expanduser("~/.hermes")
MEMORY_PATH = os.path.join(HOME, "memories", "MEMORY.md")
STATE_PATH = os.path.join(HOME, "memories", ".window_state.json")
ARCHIVE_DIR = os.path.join(HOME, "memories", "archive")
WINDOW_SIZE = 1800
SEP = "\n\xa7\n"  # section sign separator between entries


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"total_deleted": 0, "archive_count": 0}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def archive_snapshot(text, archive_num, note=""):
    """Save current MEMORY.md text to archive."""
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"memory_{ts[:8]}_{archive_num:03d}.md"
    filepath = os.path.join(ARCHIVE_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# Archive #{archive_num} | {datetime.now()}\n")
        if note:
            f.write(f"# {note}\n")
        f.write("\n")
        f.write(text)
    return filepath


def main():
    if not os.path.exists(MEMORY_PATH):
        print("[SKIP] MEMORY.md not found")
        return {"action": "skip"}

    with open(MEMORY_PATH, encoding="utf-8") as f:
        text = f.read()

    # Normalize line endings (Windows CRLF -> LF) for cross-platform safety
    text = text.replace('\r\n', '\n')

    state = load_state()
    total_chars = len(text)
    action = "none"

    if total_chars <= WINDOW_SIZE:
        pct = round(total_chars / WINDOW_SIZE * 100, 1)
        print(f"[OK] {total_chars}/{WINDOW_SIZE} ({pct}%) | {state['archive_count']} archives")
        return {"action": "ok", "chars": total_chars, "pct": pct}

    # --- Over limit: trim needed ---
    entries = [e for e in text.split(SEP) if e.strip()]

    # Phase 1: first time hitting limit → archive full content
    if state["archive_count"] == 0:
        state["archive_count"] = 1
        path = archive_snapshot(text, 1, "Full snapshot before first trim")
        print(f"[ARCHIVE #1] {len(entries)} entries, {total_chars} chars -> {path}")
        save_state(state)

    # Trim oldest entries from front until under limit
    trimmed_count = 0
    while entries and len(SEP.join(entries)) > WINDOW_SIZE:
        entries.pop(0)
        trimmed_count += 1

    new_text = SEP.join(entries)
    if not new_text.endswith("\n"):
        new_text += "\n"

    trimmed_chars = total_chars - len(new_text)

    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        f.write(new_text)

    state["total_deleted"] += trimmed_chars
    action = "trim"

    # Phase 2+: check if cumulative deletions trigger next archive
    if state["total_deleted"] >= WINDOW_SIZE:
        state["archive_count"] += 1
        state["total_deleted"] = 0
        path = archive_snapshot(
            new_text, state["archive_count"],
            f"Window snapshot ({len(entries)} entries)"
        )
        print(f"[ARCHIVE #{state['archive_count']}] {len(entries)} entries, "
              f"{len(new_text)} chars -> {path}")
        action = "archive"
    else:
        print(f"[TRIM] -{trimmed_chars} chars, -{trimmed_count} entries | "
              f"total_trimmed: {state['total_deleted']}/{WINDOW_SIZE} | "
              f"now: {len(new_text)} chars")

    save_state(state)

    usage_pct = round(len(new_text) / WINDOW_SIZE * 100, 1)
    print(f"[STATUS] {len(new_text)}/{WINDOW_SIZE} ({usage_pct}%) | "
          f"{len(entries)} entries | {state['archive_count']} archives")

    return {
        "action": action,
        "chars": len(new_text),
        "pct": usage_pct,
        "entries": len(entries),
        "trimmed_chars": trimmed_chars,
        "total_deleted": state["total_deleted"],
        "archives": state["archive_count"]
    }


if __name__ == "__main__":
    result = main()
    sys.exit(0 if result["action"] != "skip" else 0)
