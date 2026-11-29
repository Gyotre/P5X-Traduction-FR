"""Interface en ligne de commande unifiée pour P5X-Traduction-FR."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .catalog import iter_json_files, load_json, repo_root, strings_dir
from .compiler import build_modules, deploy_to_game, write_modules
from .release import make_launcher_release
from .validator import validate_catalog


def _cmd_validate(args: argparse.Namespace) -> int:
    report = validate_catalog(strings_dir())
    issues = report.issues if args.strict else report.errors

    for issue in issues[: (None if args.all else 25)]:
        print(f"[{issue.severity.upper()}] {issue.file}: {issue.message} (clé: {issue.key[:70]})")

    if report.conflicts:
        print(f"\n[CONFLITS] {len(report.conflicts)} clé(s) divergente(s) :")
        for c in report.conflicts[: (None if args.all else 15)]:
            print(f"  - {c.key[:70]} ({c.first_file} vs {c.other_file})")

    print(
        f"\nRésumé: {report.files_checked} fichiers | "
        f"{len(report.errors)} erreur(s) | {len(report.warnings)} avertissement(s) | "
        f"{len(report.conflicts)} conflit(s)"
    )
    has_fail = bool(report.errors) or (args.strict and bool(report.warnings)) or bool(report.conflicts)
    return 1 if has_fail else 0


def _cmd_build(args: argparse.Namespace) -> int:
    out_dir = Path(args.out) if args.out else (repo_root() / "build")
    modules, stats = build_modules()
    written = write_modules(out_dir, modules)
    print(f"Build terminé: {stats['entries']} entrées dans {written} fichiers -> {out_dir}")
    if stats["conflicts"]:
        print(f"Attention: {len(stats['conflicts'])} conflit(s) détecté(s).")
    return 0


def _cmd_deploy(args: argparse.Namespace) -> int:
    count, msg = deploy_to_game(args.game_dir)
    print(f"Déploiement réussi ({count} entrées): {msg}")
    return 0


def _cmd_release(args: argparse.Namespace) -> int:
    out_dir = Path(args.out) if args.out else None
    zip_path, sha256, count = make_launcher_release(args.version, args.region, out_dir=out_dir)
    print(f"Release {args.version} générée ({count} entrées)")
    print(f"ZIP    : {zip_path}")
    print(f"SHA256 : {sha256}")
    return 0


def _cmd_stats(_args: argparse.Namespace) -> int:
    s_root = strings_dir()
    total_keys = 0
    translated = 0
    files = 0
    for path, _name, _rel in iter_json_files(s_root):
        files += 1
        data = load_json(path)
        for k, v in data.items():
            if k.strip().startswith("//") or k.strip().startswith("#"):
                continue
            total_keys += 1
            if str(v).strip():
                translated += 1
    pct = (translated / total_keys * 100) if total_keys else 0.0
    print(f"Fichiers: {files} | Traduits: {translated}/{total_keys} ({pct:.1f}%)")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    q = args.query.lower()
    s_root = strings_dir()
    hits = 0
    for path, _name, _rel in iter_json_files(s_root):
        rel = path.relative_to(s_root).as_posix()
        for k, v in load_json(path).items():
            if q in k.lower() or q in str(v).lower():
                print(f"[{rel}] {k[:70]} => {str(v)[:70]}")
                hits += 1
                if hits >= args.limit:
                    print(f"... limité à {args.limit} résultats")
                    return 0
    print(f"Total: {hits} résultat(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="p5x_fr", description="Outils P5X-Traduction-FR")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="Valide les traductions et détecte les conflits")
    p_val.add_argument("--strict", action="store_true", help="Échoue aussi sur les warnings")
    p_val.add_argument("--all", action="store_true", help="Affiche tous les problèmes")
    p_val.set_defaults(func=_cmd_validate)

    p_build = sub.add_parser("build", help="Compile les modules XUnity dans un dossier local")
    p_build.add_argument("--out", help="Dossier de sortie (défaut: ./build)")
    p_build.set_defaults(func=_cmd_build)

    p_dep = sub.add_parser("deploy", help="Compile et déploie dans le dossier du jeu")
    p_dep.add_argument("--game-dir", help="Chemin du jeu P5X")
    p_dep.set_defaults(func=_cmd_deploy)

    p_rel = sub.add_parser("release", help="Génère translation.zip et RELEASE_NOTES.md")
    p_rel.add_argument("version", help="Numéro de version (ex: 1.1.3)")
    p_rel.add_argument("--region", default="EN", help="Région source (EN, JP, TW, KR, CN)")
    p_rel.add_argument("--out", help="Dossier de sortie (défaut: ./dist)")
    p_rel.set_defaults(func=_cmd_release)

    p_stats = sub.add_parser("stats", help="Affiche l'avancement des traductions")
    p_stats.set_defaults(func=_cmd_stats)

    p_search = sub.add_parser("search", help="Recherche un texte EN ou FR")
    p_search.add_argument("query", help="Texte à chercher")
    p_search.add_argument("--limit", type=int, default=30)
    p_search.set_defaults(func=_cmd_search)

    args = parser.parse_args(argv)
    return args.func(args)
