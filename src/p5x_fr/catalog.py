"""Gestion du catalogue de traductions (data/strings, regex, routage par module)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from .xunity import is_regex_key


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def data_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "data"


def strings_dir(root: Path | None = None) -> Path:
    return data_dir(root) / "strings"


def regex_file(root: Path | None = None) -> Path:
    return data_dir(root) / "regex" / "dynamic_rules.txt"


def docs_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "docs"


def iter_json_files(root_dir: Path) -> Iterator[tuple[Path, str, str]]:
    """Parcourt un dossier de JSON dans un ordre déterministe."""
    if not root_dir.exists():
        return
    for path in sorted(root_dir.rglob("*.json")):
        rel_dir = path.parent.relative_to(root_dir).as_posix().lower()
        if rel_dir == ".":
            rel_dir = ""
        yield path, path.name, rel_dir


def load_json(path: Path) -> dict[str, str]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: le fichier JSON doit contenir un objet clé/valeur")
    return data


def save_json(path: Path, data: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def target_module(key: str, filename: str, rel_dir: str) -> str:
    """Détermine le fichier XUnity de destination d'une entrée."""
    f_low = filename.lower()
    if is_regex_key(key) or "regex" in f_low:
        return "00_Regex_Dynamiques.txt"
    if "substitut" in f_low or rel_dir.startswith("00_config"):
        return "_Substitutions.txt"
    if rel_dir.startswith("01_personnage"):
        return "01_Kits_Personnages.txt"
    if rel_dir.startswith("02_histoire") or rel_dir.startswith("06_donjon") or "palais" in f_low:
        return "02_Histoire_et_Palais.txt"
    if rel_dir.startswith("03_vie") or rel_dir.startswith("04_social") or "confident" in f_low:
        return "03_Vie_Quotidienne_et_Confidents.txt"
    if rel_dir.startswith("05_evenement") or "collab" in rel_dir or "persona3" in f_low:
        return "04_Evenements_et_Collabs.txt"
    if rel_dir.startswith("07_persona"):
        return "05_Personas_et_Competences.txt"
    if rel_dir.startswith("08_equipement") or "carte" in f_low or "arme" in f_low:
        return "06_Equipements_Objets_Cartes.txt"
    if rel_dir.startswith("09_interface") or rel_dir.startswith("10_combat"):
        return "07_Interface_et_Combat.txt"
    return "General.txt"
