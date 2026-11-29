import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from p5x_fr.compiler import build_modules
from p5x_fr.release import make_launcher_release


class TestCompilerAndRelease(unittest.TestCase):
    def test_build_modules_deduplicates_and_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s_dir = root / "data" / "strings"
            (s_dir / "01_Personnages").mkdir(parents=True)
            (s_dir / "11_Textes_Generaux_Steam").mkdir(parents=True)
            (s_dir / "01_Personnages" / "Joker.json").write_text(
                json.dumps({"Attack": "Attaque"}), encoding="utf-8"
            )
            (s_dir / "11_Textes_Generaux_Steam" / "Part01.json").write_text(
                json.dumps({"Attack": "Attaque", "Menu": "Menu"}), encoding="utf-8"
            )
            regex = root / "data" / "regex" / "dynamic_rules.txt"
            regex.parent.mkdir(parents=True)
            regex.write_text('r:"^Lv\\.(\\d+)$"="Niv. $1"\n', encoding="utf-8")

            modules, stats = build_modules(strings_root=s_dir, base_regex_path=regex)
            self.assertEqual(stats["entries"], 3)
            self.assertEqual(stats["duplicates"], 1)
            self.assertIn("Attack=Attaque\n", modules["01_Kits_Personnages.txt"])
            self.assertIn("Menu=Menu\n", modules["General.txt"])
            self.assertIn('r:"^Lv\\.(\\d+)$"="Niv. $1"\n', modules["00_Regex_Dynamiques.txt"])

    def test_make_launcher_release_creates_zip_and_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s_dir = root / "data" / "strings" / "09_Interface_et_Menus"
            s_dir.mkdir(parents=True)
            (s_dir / "UI.json").write_text(json.dumps({"Play": "Jouer"}), encoding="utf-8")
            (root / "docs").mkdir(parents=True)
            (root / "docs" / "CHANGELOG.md").write_text("## [1.0.0]\n- Init\n", encoding="utf-8")

            zip_path, sha, count = make_launcher_release("1.0.0", "EN", root=root, out_dir=root / "dist")
            self.assertTrue(zip_path.exists())
            self.assertEqual(len(sha), 64)
            self.assertEqual(count, 1)
            notes = (root / "dist" / "RELEASE_NOTES.md").read_text(encoding="utf-8")
            self.assertIn(f"translation.zip: {sha}", notes)


if __name__ == "__main__":
    unittest.main()
