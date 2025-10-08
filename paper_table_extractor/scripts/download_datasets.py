#!/usr/bin/env python3
import argparse
import os
from pathlib import Path
import subprocess
import sys
import json
import shutil

# Ensure repo root on PYTHONPATH for potential shared utils
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(REPO_ROOT))

CONFIG_PATH = REPO_ROOT / "datasets" / "config" / "sources.yaml"

try:
    import yaml
except ImportError:
    print("PyYAML not installed. Please install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


def run(cmd: list[str], cwd: Path | None = None):
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def download_tablebank(target_dir: Path, parts: list[dict], use_gdown: bool = True):
    ensure_dir(target_dir)
    for part in parts:
        name = part.get("name")
        url = part.get("url")
        if not url:
            print(f"[skip] {name}: missing URL")
            continue
        out_path = target_dir / f"{name}.zip"
        if out_path.exists():
            print(f"[ok] {name}: already exists -> {out_path}")
            continue
        if use_gdown and "drive.google.com" in url:
            run(["python", "-m", "gdown", url, "-O", str(out_path)])
        else:
            run(["curl", "-L", url, "-o", str(out_path)])
        # unzip
        try:
            run(["unzip", "-q", str(out_path), "-d", str(target_dir)])
        except subprocess.CalledProcessError:
            print(f"[warn] unzip failed for {out_path}. Please extract manually.")


def main():
    parser = argparse.ArgumentParser(description="Download datasets for stage-1 preparation.")
    parser.add_argument("--config", type=str, default=str(CONFIG_PATH))
    parser.add_argument("--only", type=str, nargs="*", default=[], help="Subset: DocBank TableBank PubLayNet")
    parser.add_argument("--skip_docbank", action="store_true")
    parser.add_argument("--skip_tablebank", action="store_true")
    parser.add_argument("--skip_publaynet", action="store_true")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    only = set([x.lower() for x in args.only]) if args.only else None

    # DocBank (manual)
    if not args.skip_docbank and (only is None or "docbank" in only):
        dcfg = cfg.get("DocBank", {})
        if dcfg.get("enabled", False):
            target_dir = REPO_ROOT / dcfg.get("target_dir", "datasets/raw/DocBank")
            ensure_dir(target_dir)
            print("[info] DocBank is very large and often requires manual download/registration.")
            print(f"      Please place extracted files under: {target_dir}")
        else:
            print("[skip] DocBank disabled")

    # TableBank
    if not args.skip_tablebank and (only is None or "tablebank" in only):
        tcfg = cfg.get("TableBank", {})
        if tcfg.get("enabled", False):
            target_dir = REPO_ROOT / tcfg.get("target_dir", "datasets/raw/TableBank")
            download_tablebank(target_dir, tcfg.get("parts", []))
        else:
            print("[skip] TableBank disabled")

    # PubLayNet (manual/portal)
    if not args.skip_publaynet and (only is None or "publaynet" in only):
        pcfg = cfg.get("PubLayNet", {})
        if pcfg.get("enabled", False):
            target_dir = REPO_ROOT / pcfg.get("target_dir", "datasets/raw/PubLayNet")
            ensure_dir(target_dir)
            print("[info] PubLayNet requires registration on IBM portal. Please download and place:")
            print(f"      -> {target_dir}")
        else:
            print("[skip] PubLayNet disabled")

    print("\nDone. For very large datasets, manual steps are expected.\n")


if __name__ == "__main__":
    main()
