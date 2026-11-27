"""Run the Wikidata-enrichment sub-pipeline safely, one stage at a time.

The script stops at the first error, so a later stage cannot accidentally use
stale output from an earlier run. It can be launched from any working directory;
explicit relative input paths are resolved from that working directory, while
the built-in defaults and all generated outputs belong to this folder.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STAGES = ("prepare", "search", "expand", "rdf")
DEFAULT_DATASET = ROOT / "../03-json-knowledge-graph/data/level4-dataset"
DEFAULT_ABBREVIATIONS = ROOT / "../01-abbreviation-extraction/output/merged_abbreviations.json"
SEARCH_INPUT = ROOT / "wikidata_search/wikidata_search_input.json"
MATCHES = ROOT / "wikidata_search/wikidata_matches.json"
ENTITIES = ROOT / "wikidata_search/wikidata_entities.json"
GRAPH = ROOT / "wikidata_search/knowledge_graph_wikidata_entities.nt"


def resolved(path: Path) -> Path:
    """Resolve user paths from the caller's current directory."""
    return path.expanduser().resolve()


def require(path: Path, description: str) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {description}: {path}")


def run(command: list[str], dry_run: bool) -> None:
    printable = subprocess.list2cmdline(command)
    print(f"\n$ {printable}\n  working directory: {ROOT}", flush=True)
    if dry_run:
        return
    environment = {**os.environ, "PYTHONUTF8": "1"}
    subprocess.run(command, cwd=ROOT, env=environment, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DEFAULT_DATASET,
        help="Directory containing extraction JSON files (default: small project dataset)",
    )
    parser.add_argument(
        "--abbreviations",
        type=Path,
        default=DEFAULT_ABBREVIATIONS,
        help="Merged abbreviation dictionary JSON",
    )
    parser.add_argument(
        "--from-stage",
        choices=STAGES,
        default="prepare",
        help="Resume at this stage; its required input must already exist",
    )
    parser.add_argument("--search-batch-size", type=int, default=50)
    parser.add_argument("--expand-batch-size", type=int, default=25)
    parser.add_argument("--class-member-limit", type=int, default=30)
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore search/expansion checkpoint files and start those stages again",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands and validate inputs without executing them",
    )
    args = parser.parse_args()

    dataset_dir = resolved(args.dataset_dir)
    abbreviations = resolved(args.abbreviations)
    start = STAGES.index(args.from_stage)

    if start == 0:
        require(dataset_dir, "dataset directory")
        require(abbreviations, "abbreviation file")
    elif start == 1:
        require(SEARCH_INPUT, "prepared search input")
    elif start == 2:
        require(MATCHES, "Wikidata match file")
    else:
        require(ENTITIES, "expanded Wikidata entity file")

    commands: list[tuple[str, list[str]]] = [
        (
            "prepare",
            [
                sys.executable,
                "src/prepare_wikidata_search.py",
                str(dataset_dir),
                "--abbreviations",
                str(abbreviations),
            ],
        ),
        (
            "search",
            [
                sys.executable,
                "src/search_wikidata_candidates.py",
                str(SEARCH_INPUT.relative_to(ROOT)),
                "--batch-size",
                str(args.search_batch_size),
            ],
        ),
        (
            "expand",
            [
                sys.executable,
                "src/expand_wikidata_entities.py",
                str(MATCHES.relative_to(ROOT)),
                "--batch-size",
                str(args.expand_batch_size),
                "--class-member-limit",
                str(args.class_member_limit),
            ],
        ),
        (
            "rdf",
            [
                sys.executable,
                "-m",
                "rdfizer",
                "-c",
                "config/rdfizer-wikidata-entities.ini",
            ],
        ),
    ]

    if args.no_resume:
        commands[1][1].append("--no-resume")
        commands[2][1].append("--no-resume")

    started = time.monotonic()
    try:
        for stage, command in commands[start:]:
            print(f"\n{'=' * 68}\nStage: {stage}\n{'=' * 68}", flush=True)
            run(command, args.dry_run)
    except subprocess.CalledProcessError as error:
        raise SystemExit(
            f"\nPipeline stopped because stage '{stage}' returned exit code "
            f"{error.returncode}. Fix the reported error, then rerun with "
            f"--from-stage {stage}."
        ) from error

    if args.dry_run:
        print("\nDry run complete; no files were changed.")
    else:
        elapsed = time.monotonic() - started
        print(f"\nDone in {elapsed:.0f} seconds. RDF graph: {GRAPH}")


if __name__ == "__main__":
    main()
