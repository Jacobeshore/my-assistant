"""THE BANK: everything your assistant can look up.

memory.md is what it ALWAYS knows, so it stays short.
The bank/ folder is what it can LOOK UP, so it can be huge.

How a lookup works:
  1. Every file in bank/ is cut into small pieces ("chunks").
  2. The chunks go into bank.db, a search index like the one in the back
     of a textbook: for each word, it lists the chunks containing it.
  3. Your question's important words are looked up, and the best few
     chunks are handed to the brain along with your question.
"""
import re
import sqlite3
from pathlib import Path

CHUNK_SIZE = 900    # characters in one chunk, roughly a long paragraph

# Words too common to help a search.
SKIP = set("""
a about all also am an and any are as at be because been but by can could did
do does doing for from get give go going good got had has have hello help her
hey hi him his how i if in into is it its just know last let like make me my need no
not now of ok okay on one or our out please really say she should so some
something tell than thank thanks that the their them then there these they
thing things think this to today too up us use very want was we well were what
when where which who why will with would yeah yes you your
""".split())


def important_words(text):
    words = re.findall(r"\w+", text.lower())
    return list(dict.fromkeys(w for w in words if len(w) > 1 and w not in SKIP))[:20]


def cut_into_chunks(text):
    """Pack whole paragraphs together until a chunk is full."""
    chunks, current = [], ""
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        while paragraph:
            piece, paragraph = paragraph[:CHUNK_SIZE], paragraph[CHUNK_SIZE:]
            if current and len(current) + len(piece) > CHUNK_SIZE:
                chunks.append(current)
                current = ""
            current = f"{current}\n\n{piece}".strip()
    return chunks + [current] if current else chunks


class Bank:
    def __init__(self, folder="bank", index="bank.db"):
        self.folder = Path(folder)
        self.folder.mkdir(exist_ok=True)
        self.db = sqlite3.connect(index)
        self.db.execute("CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, stamp TEXT)")
        # "porter" matches word families: workout, workouts.
        self.db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS chunks
                           USING fts5(title, text, path UNINDEXED, tokenize='porter unicode61')""")
        self.already_given = set()

    def update(self):
        """Index new or changed files and forget deleted ones. Returns the file count."""
        known = dict(self.db.execute("SELECT path, stamp FROM files"))
        found = {}
        for path in self.folder.rglob("*"):
            if path.suffix in (".md", ".txt") and path.is_file():
                info = path.stat()
                found[str(path)] = f"{info.st_mtime_ns}-{info.st_size}"

        changed = [p for p, stamp in found.items() if known.get(p) != stamp]
        outdated = [p for p in known if p not in found or p in changed]
        with self.db:       # all of this is saved together, or none of it is
            if outdated:
                self.db.execute("CREATE TEMP TABLE IF NOT EXISTS outdated (path TEXT PRIMARY KEY)")
                self.db.execute("DELETE FROM outdated")
                self.db.executemany("INSERT INTO outdated VALUES (?)", [(p,) for p in outdated])
                self.db.execute("DELETE FROM chunks WHERE path IN (SELECT path FROM outdated)")
                self.db.execute("DELETE FROM files WHERE path IN (SELECT path FROM outdated)")
            for path in changed:
                text = Path(path).read_text(encoding="utf-8", errors="replace")
                title = Path(path).stem
                self.db.executemany("INSERT INTO chunks VALUES (?, ?, ?)",
                                    [(title, chunk, path) for chunk in cut_into_chunks(text)])
                self.db.execute("INSERT INTO files VALUES (?, ?)", (path, found[path]))
        return len(found)

    def search(self, question, limit=3):
        """Return the best chunks as (id, title, text), best first."""
        words = important_words(question)
        if not words:
            return []
        # bm25 is a classic ranking formula. Rare words count for more, and so
        # do words that repeat within a chunk. A title match counts triple.
        rows = self.db.execute(
            """SELECT rowid, title, text FROM chunks WHERE chunks MATCH ?
               ORDER BY bm25(chunks, 3.0, 1.0) LIMIT 40""",
            (" OR ".join(f'"{w}"' for w in words),)).fetchall()

        # One shared word is usually a coincidence, so ask for two.
        needed = min(2, len(words))
        matches = dict.fromkeys((row[0] for row in rows), 0)
        spots = ",".join("?" * len(matches))
        for word in words:
            for (rowid,) in self.db.execute(
                    f"SELECT rowid FROM chunks WHERE chunks MATCH ? AND rowid IN ({spots})",
                    (f'"{word}"', *matches)):
                matches[rowid] += 1
        return [row for row in rows if matches[row[0]] >= needed][:limit]

    def look_up(self, question, limit=3):
        """Find notes for the brain. Returns (titles, notes as text)."""
        # The brain remembers this conversation, so don't repeat a chunk.
        # Compare the text itself, so a note that has changed counts as new.
        new = [r for r in self.search(question, limit) if r[2] not in self.already_given]
        self.already_given.update(r[2] for r in new)
        titles = list(dict.fromkeys(title for _, title, _ in new))
        return titles, "\n\n".join(f"[{title}]\n{text}" for _, title, text in new)

    def add_note(self, note, day):
        with open(self.folder / "my notes.md", "a", encoding="utf-8") as file:
            file.write(f"{day}: {note}\n\n")
        self.update()
