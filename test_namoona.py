"""Offline checks against the repository's published Quran database."""
import unittest
import server


class NamoonaTests(unittest.TestCase):
    def test_english_and_urdu_are_distinct(self):
        for verse in ("1:1", "42:5", "2:255"):
            both = server.execute_tool("fetch_tafsir", {"ayahs": verse, "source": "namoona"})
            n = both["tafseer_e_namoona"]
            self.assertTrue(n["content_en"] and n["content_ur"])
            self.assertEqual(n["content"], n["content_ur"] + "\n\n---\n\n" + n["content_en"])
            for lang in ("en", "ur"):
                result = server.execute_tool("fetch_tafseer", {"ayahs": verse, "source": lang + "-namoona"})
                self.assertEqual(result["tafseer_e_namoona"]["content"], n["content_" + lang])
                self.assertEqual(result["results"]["namoona"][0]["text"], n["content_" + lang])

    def test_translation_credit(self):
        result = server.execute_tool("fetch_translation", {"surah": 42, "ayah": 5})
        verse = result["verses"][0]
        en = verse["namoona_english"]
        self.assertEqual(en["translator"], "Abdullah Yusuf Ali")
        self.assertTrue(en["source_url"].endswith("/42#ayah-5"))
        self.assertEqual(verse["english"], en["translation"] + "\n[Shakir]: " + en["alternative_shakir"])

    def test_grouped_commentary(self):
        result = server.execute_tool("fetch_tafsir", {"ayahs":"2:45", "source":"en-namoona"})
        en = result["tafseer_e_namoona"]["content"]
        self.assertIn("Ayah 46", en)
        self.assertNotIn("\n\n---\n\n", en)

    def test_absent_language(self):
        self.assertEqual(server._namoona_languages(""), ("", ""))
        self.assertEqual(server._namoona_languages("Only English"), ("", "Only English"))
        self.assertEqual(server._namoona_languages("صرف اردو"), ("صرف اردو", ""))


if __name__ == "__main__":
    unittest.main()
