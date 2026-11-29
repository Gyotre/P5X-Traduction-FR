import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from p5x_fr.validator import check_entry, validate_catalog


class TestValidator(unittest.TestCase):
    def test_balanced_tags_and_vars_ok(self):
        issues = check_entry("Deal <color=#fff>$1</color> dmg", "Inflige <color=#fff>$1</color> dégâts")
        self.assertEqual(issues, [])

    def test_unbalanced_tag_is_error(self):
        issues = check_entry("<color=#fff>Hi</color>", "<color=#fff>Salut")
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].severity, "error")

    def test_optional_regex_tags_not_flagged_as_error(self):
        key = 'r:"(?s)^When gaining a (?:<link.*?>)?(?:<u>)?Track(?:</u>)?(?:</link>)?$"'
        val = "Quand vous gagnez une <link=1><u>Piste</u></link>"
        issues = check_entry(key, val)
        self.assertEqual(issues, [])

    def test_unknown_variable_is_error(self):
        issues = check_entry("Gain $1 HP", "Gagne $1 $2 PV")
        self.assertTrue(any(i.severity == "error" for i in issues))

    def test_validate_catalog_detects_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text(json.dumps({"Hello": "Bonjour"}), encoding="utf-8")
            (root / "b.json").write_text(json.dumps({"Hello": "Salut"}), encoding="utf-8")
            report = validate_catalog(root)
            self.assertEqual(report.files_checked, 2)
            self.assertEqual(len(report.conflicts), 1)


if __name__ == "__main__":
    unittest.main()
