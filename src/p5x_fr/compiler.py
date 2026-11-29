"""Compilation des traductions vers les modules XUnity et déploiement local."""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from .catalog import iter_json_files, load_json, regex_file, repo_root, strings_dir, target_module
from .xunity import MODULE_NAMES, XUNITY_FILES, ensure_xunity_config, format_line, split_base_line

DEFAULT_GAME_DIR = r"E:\SteamLibrary\steamapps\common\P5X\client\pc"


def local_config_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / "local_config.json"


def load_local_config(root: Path | None = None) -> dict:
    cfg = {
        "game_path": DEFAULT_GAME_DIR,
        "region": "EN",
        "protagoniste_prenom": "",
        "protagoniste_nom": "",
        "masquer_uid": False,
    }
    path = local_config_path(root)
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg


def save_local_config(cfg: dict, root: Path | None = None) -> None:
    path = local_config_path(root)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def build_modules(
    strings_root: Path | None = None,
    base_regex_path: Path | None = None,
    prota_prenom: str = "",
    prota_nom: str = "",
    masquer_uid: bool = False,
) -> tuple[dict[str, list[str]], dict]:
    """Compile data/strings et data/regex en modules XUnity prêts à écrire."""
    s_root = strings_root or strings_dir()
    r_file = base_regex_path or regex_file()

    modules: dict[str, list[str]] = {name: [] for name in MODULE_NAMES}
    seen: dict[str, tuple[str, str]] = {}
    conflicts: list[tuple[str, str, str, str, str]] = []
    errors: list[str] = []
    duplicates = 0

    for name in (f"{prota_prenom} {prota_nom}".strip(), prota_prenom.strip(), prota_nom.strip()):
        if name and name not in seen:
            seen[name] = (name, "local_config.json")
            line = format_line(name, name)
            if line:
                modules["_Substitutions.txt"].append(line)

    if masquer_uid:
        modules["00_Regex_Dynamiques.txt"].append("// --- MODE STREAM (MASQUER UID) ---\n")
        modules["00_Regex_Dynamiques.txt"].append('r:"^ID:(\\d+)$"=""\n\n')

    if r_file.exists():
        with open(r_file, "r", encoding="utf-8", errors="ignore") as f:
            for raw_line in f:
                s = raw_line.strip()
                if not s or s.startswith("//"):
                    continue
                kv = split_base_line(s)
                if kv is None:
                    continue
                k, v = kv
                if k not in seen:
                    seen[k] = (v, r_file.name)
                    formatted = format_line(k, v)
                    if formatted:
                        modules["00_Regex_Dynamiques.txt"].append(formatted)

    for path, filename, rel_dir in iter_json_files(s_root):
        try:
            data = load_json(path)
        except Exception as exc:
            errors.append(f"{filename}: {exc}")
            continue

        rel_file = path.relative_to(s_root).as_posix()
        for raw_k, raw_v in data.items():
            key = raw_k.strip()
            val = str(raw_v).strip()
            module = target_module(key, filename, rel_dir)

            if not val and module == "_Substitutions.txt":
                val = key
            if not key or not val:
                continue

            if key in seen:
                duplicates += 1
                kept_val, kept_file = seen[key]
                if kept_val != val:
                    conflicts.append((key, kept_val, kept_file, val, rel_file))
                continue

            formatted = format_line(key, val)
            if formatted:
                seen[key] = (val, rel_file)
                modules[module].append(formatted)

    stats = {
        "entries": sum(1 for lines in modules.values() for l in lines if l.strip() and not l.startswith("//")),
        "duplicates": duplicates,
        "conflicts": conflicts,
        "errors": errors,
    }
    return modules, stats


def write_modules(dest_dir: Path, modules: dict[str, list[str]]) -> int:
    dest_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for mod_name, lines in modules.items():
        out_p = dest_dir / mod_name
        if lines:
            with open(out_p, "w", encoding="utf-8") as f:
                f.writelines(lines)
            written += 1
        elif out_p.exists() and mod_name not in XUNITY_FILES:
            out_p.unlink()
    return written


def move_legacy_files(text_dir: Path) -> int:
    legacy = [
        f
        for f in os.listdir(text_dir)
        if f.lower().endswith(".txt") and f not in MODULE_NAMES and f not in XUNITY_FILES
    ]
    if not legacy:
        return 0
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = text_dir.parent / f"_anciens_fichiers_{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for f in legacy:
        shutil.move(str(text_dir / f), str(backup_dir / f))
    return len(legacy)


def deploy_to_game(game_dir: str | Path | None = None, root: Path | None = None) -> tuple[int, str]:
    cfg = load_local_config(root)
    target = Path(game_dir or cfg.get("game_path") or DEFAULT_GAME_DIR)

    modules, stats = build_modules(
        strings_root=strings_dir(root),
        base_regex_path=regex_file(root),
        prota_prenom=cfg.get("protagoniste_prenom", "").strip(),
        prota_nom=cfg.get("protagoniste_nom", "").strip(),
        masquer_uid=bool(cfg.get("masquer_uid", False)),
    )

    if not target.exists():
        raise FileNotFoundError(f"Dossier du jeu introuvable : {target}")

    dest_game_dir = target / "BepInEx" / "Translation" / "fr" / "Text"
    dest_game_dir.mkdir(parents=True, exist_ok=True)
    move_legacy_files(dest_game_dir)
    written = write_modules(dest_game_dir, modules)
    ini_status = ensure_xunity_config(str(target), cfg.get("region", "EN"))
    return stats["entries"], f"{written} modules déployés dans {dest_game_dir} ({ini_status})"
