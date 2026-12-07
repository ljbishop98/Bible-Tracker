#!/usr/bin/env python3
"""Builds web-bible.json — the full World English Bible (public domain) bundled into Cultivate.

Run from the project folder:   python3 tools/build_web_bible.py

Downloads the 66 book files from github.com/TehShrike/world-english-bible (WEB text, public
domain), joins each verse's pieces (poetry splits verses across lines), and writes one compact
file the app loads on demand:

    { "translation": "WEB", "books": { "Genesis": [ ["v1 text", "v2 text", ...], ...chapters ] } }

It checks every book's chapter count against the app's own book list and stops loudly if
anything is missing, so a bad download can never ship.
"""
import json, os, re, subprocess, sys, time, urllib.request

def download(url):
    """Fetch with retries. macOS's system Python sometimes times out on HTTPS handshakes, so
    each attempt tries Python first, then the system curl (which uses macOS's own networking)."""
    last = None
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            last = e
        try:
            out = subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "60", url],
                                 capture_output=True, check=True)
            return out.stdout.decode("utf-8")
        except Exception as e:
            last = e
        print(f"    retrying ({attempt}/4)…")
        time.sleep(2 * attempt)
    sys.exit(f"STOP: couldn't download {url}\n  ({last})\nCheck your internet connection and run the script again. Nothing was written.")

BOOKS = [
    ("Genesis",50),("Exodus",40),("Leviticus",27),("Numbers",36),("Deuteronomy",34),("Joshua",24),
    ("Judges",21),("Ruth",4),("1 Samuel",31),("2 Samuel",24),("1 Kings",22),("2 Kings",25),
    ("1 Chronicles",29),("2 Chronicles",36),("Ezra",10),("Nehemiah",13),("Esther",10),("Job",42),
    ("Psalms",150),("Proverbs",31),("Ecclesiastes",12),("Song of Solomon",8),("Isaiah",66),
    ("Jeremiah",52),("Lamentations",5),("Ezekiel",48),("Daniel",12),("Hosea",14),("Joel",3),
    ("Amos",9),("Obadiah",1),("Jonah",4),("Micah",7),("Nahum",3),("Habakkuk",3),("Zephaniah",3),
    ("Haggai",2),("Zechariah",14),("Malachi",4),("Matthew",28),("Mark",16),("Luke",24),("John",21),
    ("Acts",28),("Romans",16),("1 Corinthians",16),("2 Corinthians",13),("Galatians",6),
    ("Ephesians",6),("Philippians",4),("Colossians",4),("1 Thessalonians",5),("2 Thessalonians",3),
    ("1 Timothy",6),("2 Timothy",4),("Titus",3),("Philemon",1),("Hebrews",13),("James",5),
    ("1 Peter",5),("2 Peter",3),("1 John",5),("2 John",1),("3 John",1),("Jude",1),("Revelation",22),
]
SOURCE = "https://raw.githubusercontent.com/TehShrike/world-english-bible/master/json/{}.json"

def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(root, "web-bible.json")
    books = {}
    total_verses = 0
    for name, expected_chapters in BOOKS:
        slug = name.lower().replace(" ", "")
        items = json.loads(download(SOURCE.format(slug)))
        chapters = {}
        for it in items:
            ch, vs, val = it.get("chapterNumber"), it.get("verseNumber"), it.get("value")
            if ch is None or vs is None or not isinstance(val, str):
                continue
            chapters.setdefault(ch, {}).setdefault(vs, []).append(val)
        if len(chapters) != expected_chapters:
            sys.exit(f"STOP: {name} has {len(chapters)} chapters, expected {expected_chapters}.")
        out = []
        for ch in range(1, expected_chapters + 1):
            verses = chapters.get(ch)
            if not verses:
                sys.exit(f"STOP: {name} {ch} is missing.")
            last = max(verses)
            row = []
            for v in range(1, last + 1):
                text = " ".join(verses.get(v, []))
                row.append(re.sub(r"\s+", " ", text).strip())
            total_verses += len(row)
            out.append(row)
        books[name] = out
        print(f"  {name}: {expected_chapters} chapters")
    # The full Bible is ~31,100 verses; anything far below means a broken download. Checked
    # BEFORE writing, so a bad build never replaces a good file.
    if total_verses < 30000:
        sys.exit(f"STOP: only {total_verses:,} verses — something went wrong. Nothing was written.")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"translation": "WEB", "books": books}, f, ensure_ascii=False, separators=(",", ":"))
    size_mb = os.path.getsize(out_path) / 1_000_000
    print(f"\nDone: 66 books, {total_verses:,} verses -> web-bible.json ({size_mb:.1f} MB)")

if __name__ == "__main__":
    main()
