import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from p5x_fr.xunity import format_line, is_regex_key, split_base_line


class TestXUnity(unittest.TestCase):
    def test_format_line_escapes_equals_and_newlines(self):
        line = format_line("HP=<color=#fff>100</color>", "PV=<color=#fff>100</color>\nMax")
        self.assertEqual(line, r"HP\=<color\=#fff>100</color>=PV\=<color\=#fff>100</color>\nMax" + "\n")

    def test_format_line_regex_quotes(self):
        line = format_line('r:"^Attack (\\d+)$"', '"Attaque $1"')
        self.assertEqual(line, 'r:"^Attack (\\d+)$"="Attaque $1"\n')

    def test_format_line_ignores_comments_and_empty(self):
        self.assertIsNone(format_line("// comment", "val"))
        self.assertIsNone(format_line("key", "   "))

    def test_split_base_line(self):
        self.assertEqual(split_base_line('r:"^Foo$"="Bar"'), ('r:"^Foo$"', '"Bar"'))
        self.assertEqual(split_base_line("<color=#fff>Hi</color>=Salut"), ("<color=#fff>Hi</color>", "Salut"))
        self.assertTrue(is_regex_key('sr:"foo"'))


if __name__ == "__main__":
    unittest.main()
