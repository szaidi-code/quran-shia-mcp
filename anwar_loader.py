#!/usr/bin/env python3
"""
Loader and validator for Allama Hussain Bakhsh Jara's Urdu Quran translation
from Tafsir Anwar-ul-Najaf fi Asrar al-Mushaf (data/anwar/ur.anwar.txt).

Attribution:
- Translation: Tafsir Anwar-ul-Najaf fi Asrar al-Mushaf (تفسیر انوار النجف فی اسرار المصحف)
- Scholar: Hujjatul Islam Allama Hussain Bakhsh Jara (علامہ حسین بخش جاڑا)
- Publisher: Maktaba Anwar-ul-Najaf, Darya Khan, District Bhakkar
"""
import sqlite3
from pathlib import Path

import jawadi_loader

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "quran_shia.db"
DATA_PATH = BASE_DIR / "data" / "anwar" / "ur.anwar.txt"

ATTRIBUTION = {
    "id": "ur.anwar",
    "name": "ترجمہ تفسیر انوار النجف",
    "translator": "Allama Hussain Bakhsh Jara (علامہ حسین بخش جاڑا)",
    "language": "ur",
    "source": "Tafsir Anwar-ul-Najaf fi Asrar al-Mushaf (Maktaba Anwar-ul-Najaf, Darya Khan)",
    "source_url": "https://ur.wikishia.net/view/%D8%AD%D8%B3%DB%8C%D9%86_%D8%A8%D8%AE%D8%B4_%D8%AC%D8%A7%DA%91%D8%A7",
    "license": "Scholarly non-commercial edition digitized from Tafsir Anwar-ul-Najaf with attribution",
}

TOTAL_AYAHS = jawadi_loader.TOTAL_AYAHS  # 6236


def parse_and_validate(data_path=DATA_PATH):
    """
    Parses data/anwar/ur.anwar.txt (pipe-delimited: surah|ayah|text) and validates
    that all 6,236 canonical ayahs across surahs 1..114 are present.
    """
    path = Path(data_path)
    if not path.exists():
        raise FileNotFoundError(f"Anwar-ul-Najaf translation file not found: {path}")

    raw_content = path.read_text(encoding="utf-8")
    rows = []
    seen = set()

    for line_no, line in enumerate(raw_content.splitlines(), start=1):
        if not line or line.startswith("#"):
            continue
        parts = line.split("|", 2)
        if len(parts) != 3:
            raise ValueError(f"Malformed line {line_no} in {path}: {line!r}")
        try:
            surah = int(parts[0])
            ayah = int(parts[1])
        except ValueError as exc:
            raise ValueError(f"Invalid surah/ayah numbers at line {line_no}: {line!r}") from exc

        text = parts[2].strip()
        if not text:
            raise ValueError(f"Empty translation text at {surah}:{ayah} (line {line_no})")

        jawadi_loader.validate_surah_ayah(surah, ayah)
        verse_key = f"{surah}:{ayah}"
        if verse_key in seen:
            raise ValueError(f"Duplicate verse {verse_key} at line {line_no}")
        seen.add(verse_key)
        rows.append((verse_key, surah, ayah, text))

    if len(rows) != TOTAL_AYAHS:
        raise ValueError(f"Expected {TOTAL_AYAHS} ayahs in {path}, found {len(rows)}")

    for s, count in jawadi_loader.AYAH_COUNTS.items():
        for a in range(1, count + 1):
            vk = f"{s}:{a}"
            if vk not in seen:
                raise ValueError(f"Missing expected verse {vk} in {path}")

    return rows


def load(conn=None, db_path=DB_PATH, data_path=DATA_PATH):
    """
    Validates ur.anwar.txt and (re)creates the translation_anwar table.
    Returns the number of loaded rows (6236).
    """
    if not Path(data_path).exists():
        return 0
    rows = parse_and_validate(data_path)
    own_conn = False
    if conn is None:
        conn = sqlite3.connect(db_path)
        own_conn = True

    try:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS translation_anwar")
        cur.execute(
            """
            CREATE TABLE translation_anwar (
                verse_key TEXT PRIMARY KEY,
                surah INTEGER NOT NULL,
                ayah INTEGER NOT NULL,
                text TEXT NOT NULL
            )
            """
        )
        cur.execute(
            "CREATE INDEX idx_translation_anwar_surah_ayah ON translation_anwar(surah, ayah)"
        )
        cur.executemany(
            "INSERT INTO translation_anwar (verse_key, surah, ayah, text) VALUES (?, ?, ?, ?)",
            rows,
        )
        conn.commit()
        return len(rows)
    finally:
        if own_conn:
            conn.close()


def ensure_loaded(conn=None, db_path=DB_PATH, data_path=DATA_PATH):
    """
    Ensures translation_anwar exists and contains all 6,236 verses;
    loads from data/anwar/ur.anwar.txt if missing or incomplete.
    """
    own_conn = False
    if conn is None:
        conn = sqlite3.connect(db_path)
        own_conn = True

    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='translation_anwar'"
        )
        if cur.fetchone():
            cur.execute("SELECT COUNT(*) FROM translation_anwar")
            count = cur.fetchone()[0]
            if count == TOTAL_AYAHS:
                return count
        return load(conn=conn, db_path=db_path, data_path=data_path)
    finally:
        if own_conn:
            conn.close()


if __name__ == "__main__":
    loaded = load()
    print(f"Loaded {loaded} verses into translation_anwar.")
