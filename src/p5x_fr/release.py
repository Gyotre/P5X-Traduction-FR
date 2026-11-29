"""Génération des packs de release compatibles avec P5XfrLauncher."""

from __future__ import annotations

import hashlib
import os
import re
import zipfile
from pathlib import Path

from .catalog import docs_dir, regex_file, repo_root, strings_dir
from .compiler import build_modules
from .xunity import DEFAULT_INI, REGION_LANG_MAP


def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def extract_changelog(version: str, changelog_path: Path) -> str:
    if not changelog_path.exists():
        return ""
    v_clean = version.lstrip("v")
    content = changelog_path.read_text(encoding="utf-8")
    pattern = rf"##\s*\[v?{re.escape(v_clean)}\][^\n]*\n(.*?)(?=\n---\s*\n|\n##\s*\[|\Z)"
    match = re.search(pattern, content, re.DOTALL)
    return match.group(1).strip() if match else ""


def make_launcher_release(
    version: str = "1.1.3",
    region: str = "EN",
    root: Path | None = None,
    out_dir: Path | None = None,
) -> tuple[Path, str, int]:
    base = root or repo_root()
    release_dir = out_dir or (base / "dist")
    release_dir.mkdir(parents=True, exist_ok=True)

    zip_path = release_dir / "translation.zip"
    modules, stats = build_modules(strings_root=strings_dir(base), base_regex_path=regex_file(base))

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        text_dir = Path("BepInEx") / "Translation" / "fr" / "Text"
        for mod_name, lines in modules.items():
            if lines:
                z.writestr((text_dir / mod_name).as_posix(), "".join(lines))

        from_lang = REGION_LANG_MAP.get(region.upper(), "en")
        z.writestr(
            (Path("BepInEx") / "config" / "AutoTranslatorConfig.ini").as_posix(),
            DEFAULT_INI.format(from_lang=from_lang),
        )

    sha256 = compute_sha256(zip_path)
    v_tag = f"v{version.lstrip('v')}"
    notes_body = extract_changelog(version, docs_dir(base) / "CHANGELOG.md")
    if not notes_body:
        notes_body = f"Mise à jour de la traduction française pour Persona 5: The Phantom X ({v_tag})."

    release_notes = f"""## Traduction Française — Persona 5: The Phantom X ({v_tag})

Cette version est entièrement compatible avec **[P5XfrLauncher de Garloulou](https://github.com/Garloulou/P5XfrLauncher)**.

{notes_body}

---

### Empreinte de vérification (SHA-256)
translation.zip: {sha256}

---
*Mise à jour automatique par GitHub Actions pour P5XfrLauncher.*
"""
    (release_dir / "RELEASE_NOTES.md").write_text(release_notes, encoding="utf-8")
    return zip_path, sha256, stats["entries"]
