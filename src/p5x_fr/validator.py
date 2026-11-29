"""Validation des fichiers de traduction (JSON, balises Unity, variables, conflits)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import iter_json_files, load_json
from .xunity import is_regex_key

TAGS = ("color", "size", "b", "i", "u", "link")
RE_VARS = re.compile(r"\$\d+|\{\{[A-Z]\}\}")


@dataclass
class Issue:
    file: str
    key: str
    message: str
    severity: str = "error"  # "error" | "warning"


@dataclass
class Conflict:
    key: str
    first_val: str
    first_file: str
    other_val: str
    other_file: str


@dataclass
class ValidationReport:
    files_checked: int = 0
    issues: list[Issue] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def tag_balance(text: str, tag: str) -> tuple[int, int]:
    open_count = len(re.findall(rf"<{tag}(?:\\?=[^>]*|\s[^>]*)?>", text, re.IGNORECASE))
    close_count = len(re.findall(rf"</{tag}>", text, re.IGNORECASE))
    return open_count, close_count


def _strip_optional_regex_tags(pattern: str) -> str:
    # Dans les clés regex, des groupes optionnels comme (?:<link.*?>)? ou (?:</link>)?
    # déséquilibrent le comptage naïf des balises.
    return re.sub(r"\(\?:</?[a-z]+[^>]*>\)\?", "", pattern, flags=re.IGNORECASE)


def check_entry(key: str, val: str, rel_file: str = "") -> list[Issue]:
    issues: list[Issue] = []
    regex_mode = is_regex_key(key)
    cmp_key = _strip_optional_regex_tags(key) if regex_mode else key

    for tag in TAGS:
        o_val, c_val = tag_balance(val, tag)
        o_key, c_key = tag_balance(cmp_key, tag)
        if o_val - c_val != o_key - c_key:
            issues.append(
                Issue(
                    file=rel_file,
                    key=key,
                    message=(
                        f"balise <{tag}> déséquilibrée (ouvert: {o_val}, fermé: {c_val} ; "
                        f"attendu diff: {o_key - c_key})"
                    ),
                    severity="warning" if regex_mode else "error",
                )
            )

    if regex_mode:
        return issues

    missing = sorted(set(RE_VARS.findall(key)) - set(RE_VARS.findall(val)), key=lambda s: (len(s), s))
    extra = sorted(set(RE_VARS.findall(val)) - set(RE_VARS.findall(key)), key=lambda s: (len(s), s))
    if missing:
        issues.append(
            Issue(
                file=rel_file,
                key=key,
                message=f"variable(s) manquante(s) : {' '.join(missing)}",
                severity="warning",
            )
        )
    if extra:
        issues.append(
            Issue(
                file=rel_file,
                key=key,
                message=f"variable(s) inconnue(s) : {' '.join(extra)}",
                severity="error",
            )
        )

    if "\n" in val and "\n" not in key:
        issues.append(
            Issue(
                file=rel_file,
                key=key,
                message="vrai retour à la ligne dans la traduction (utiliser \\n)",
                severity="error",
            )
        )
    return issues


def validate_catalog(strings_root: Path) -> ValidationReport:
    report = ValidationReport()
    seen: dict[str, tuple[str, str]] = {}

    for path, _name, _rel_dir in iter_json_files(strings_root):
        report.files_checked += 1
        rel = path.relative_to(strings_root).as_posix()
        try:
            data = load_json(path)
        except Exception as exc:
            report.issues.append(Issue(file=rel, key="<JSON>", message=f"JSON illisible ({exc})"))
            continue

        for raw_k, raw_v in data.items():
            val = str(raw_v).strip()
            if not val:
                continue
            key = raw_k.strip()
            if key.startswith("//") or key.startswith("#"):
                continue

            report.issues.extend(check_entry(key, val, rel_file=rel))

            if key in seen and seen[key][0] != val:
                report.conflicts.append(
                    Conflict(
                        key=key,
                        first_val=seen[key][0],
                        first_file=seen[key][1],
                        other_val=val,
                        other_file=rel,
                    )
                )
            elif key not in seen:
                seen[key] = (val, rel)

    return report
