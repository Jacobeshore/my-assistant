"""Turn your Claude data export into readable files in bank/.

    1. claude.ai > Settings > Privacy > Export data
    2. Put every ZIP it gives you into the exports/ folder
    3. .venv/bin/python import_claude.py

Safe to run again with a newer export: chats are updated, not duplicated.
"""
import io
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path

from bank import Bank

BANK = Path("bank")


def find_json(path):
    """Yield (name, text) for each JSON file in a folder, ZIP, or ZIP in a ZIP."""
    if path.is_dir():
        for child in sorted(path.iterdir()):
            yield from find_json(child)
    elif path.suffix.lower() == ".json":
        yield path.as_posix(), path.read_text(encoding="utf-8", errors="replace")
    elif path.suffix.lower() == ".zip":
        yield from open_zip(path)


def open_zip(source):
    with zipfile.ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith("__MACOSX"):
                continue
            if name.lower().endswith(".zip"):
                yield from open_zip(io.BytesIO(archive.read(name)))
            elif name.lower().endswith(".json"):
                yield name, archive.read(name).decode("utf-8", errors="replace")


def items(text):
    """Yield the things in a JSON file one at a time, so a huge file still fits in memory."""
    text = text.lstrip("\ufeff \r\n\t")
    if not text.startswith("["):
        yield json.loads(text)
        return
    decoder = json.JSONDecoder()
    skip = re.compile(r"[\s,]*")
    spot = skip.match(text, 1).end()
    while spot < len(text) and text[spot] != "]":
        item, spot = decoder.raw_decode(text, spot)
        yield item
        spot = skip.match(text, spot).end()


def save(folder, title, item_id, text):
    safe = re.sub(r"[^\w\s.,()+-]", " ", title)
    safe = re.sub(r"\s+", " ", safe).strip(" .")[:70] or "Untitled"
    folder = BANK / folder
    folder.mkdir(parents=True, exist_ok=True)
    tag = re.sub(r"\W", "", str(item_id))[:8]
    # A renamed chat gets a new file name, so remove the old one.
    for old in folder.glob(f"*~{tag}.md") if tag else []:
        old.unlink()
    (folder / f"{safe} ~{tag}.md").write_text(text, encoding="utf-8")


def message_text(message):
    blocks = message.get("content")
    if isinstance(blocks, str):
        return blocks.strip()
    # Keep what was said. Skip the hidden thinking and tool activity.
    said = [b.get("text") or "" for b in blocks or [] if b.get("type") == "text"]
    return "\n\n".join(said).strip() or (message.get("text") or "").strip()


def save_chat(chat):
    lines = []
    for message in chat["chat_messages"]:
        text = message_text(message)
        if text:
            who = "Me" if message.get("sender") == "human" else "Claude"
            lines.append(f"{who}: {text}")
    if not lines:
        return False
    day = (chat.get("created_at") or "")[:10]
    save("chats", f"{day} {chat.get('name') or 'Untitled'}", chat.get("uuid", ""),
         "\n\n".join(lines))
    return True


def save_project(project):
    parts = [project.get("description") or "", project.get("prompt_template") or ""]
    for doc in project.get("docs") or []:
        parts.append(f"{doc.get('filename', '')}\n\n{doc.get('content') or ''}")
    text = "\n\n".join(p for p in parts if p.strip())
    if text:
        save("projects", f"Project {project.get('name') or 'Untitled'}",
             project.get("uuid", ""), text)
    return bool(text)


def save_memories(data):
    count = 0
    if data.get("conversations_memory"):
        save("claude memory", "Claude memory summary", "summary", data["conversations_memory"])
        count += 1
    for project_id, text in (data.get("project_memories") or {}).items():
        if text:
            save("claude memory", "Claude project memory", project_id, str(text))
            count += 1
    for number, file in enumerate(data.get("memory_files") or []):
        if file.get("content"):
            name = (file.get("path") or "").strip("/").removesuffix(".md").replace("/", " ")
            save("claude memory", f"Claude memory {name}", f"file{number}", file["content"])
            count += 1
    return count


def main():
    sources = [Path(p) for p in sys.argv[1:]] or [Path("exports")]
    if not sources[0].exists():
        Path("exports").mkdir(exist_ok=True)
    with open("config.toml", "rb") as file:
        skip = [w.lower() for w in tomllib.load(file).get("bank_skip", [])]

    counts = {"chats": 0, "projects": 0, "memories": 0, "skipped": 0}
    for source in sources:
        for name, text in find_json(source):
            print(f"  reading {name}")
            try:
                for item in items(text):
                    if not isinstance(item, dict):
                        continue
                    title = str(item.get("name") or "").lower()
                    if any(word in title for word in skip):
                        counts["skipped"] += 1
                    elif isinstance(item.get("chat_messages"), list):
                        counts["chats"] += save_chat(item)
                    elif "prompt_template" in item or "docs" in item:
                        counts["projects"] += save_project(item)
                    elif any(k in item for k in
                             ("conversations_memory", "project_memories", "memory_files")):
                        counts["memories"] += save_memories(item)
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                print(f"  couldn't finish {name}: {error}")

    if not any(counts.values()):
        print("Nothing found. Put your export ZIPs in the exports/ folder and run this again.")
        return
    print("Saved: " + ", ".join(f"{n} {what}" for what, n in counts.items()))
    print("Building the search index...")
    print(f"Done. The bank has {Bank().update()} files.")


if __name__ == "__main__":
    main()
