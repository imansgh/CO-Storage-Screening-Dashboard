"""Command-line interface for the CO₂ Storage Screening Dashboard.

Provides the ``cssd`` console entry point declared in ``pyproject.toml``.

Subcommands:
  assess   Screen a single formation from a JSON file (or stdin).
  batch    Screen a portfolio of formations and rank them.
  config   Print a summary of the active configuration.

Input JSON maps directly onto :class:`~cssd.models.formation.FormationData`
fields. ``assess`` expects a single JSON object; ``batch`` expects a JSON
array of objects.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import ValidationError

from cssd import __version__
from cssd.config.loader import ConfigLoader, load_config
from cssd.models.formation import FormationData
from cssd.reports import build_excel, build_json, build_pdf
from cssd.services.batch import run_batch_assessment
from cssd.services.pipeline import run_assessment

if TYPE_CHECKING:
    from collections.abc import Sequence

    from cssd.models.assessment import StorageAssessment

__all__ = ["main"]


def _read_json(path: str) -> object:
    """Load JSON from a file path, or from stdin when ``path`` is ``-``.

    Args:
        path: Filesystem path, or ``-`` to read standard input.

    Returns:
        The decoded JSON value.

    """
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(text)


def _load_config(config_dir: str | None) -> ConfigLoader:
    """Load and validate configuration from an optional custom directory.

    Args:
        config_dir: Path to a custom config directory, or ``None`` for the
            packaged defaults.

    Returns:
        A validated :class:`ConfigLoader`.

    """
    cfg = ConfigLoader(config_dir=Path(config_dir)) if config_dir else load_config()
    cfg.validate()
    return cfg


def _print_summary(assessment: StorageAssessment) -> None:
    """Print a concise human-readable summary of an assessment to stdout.

    Args:
        assessment: The completed storage assessment.

    """
    print(f"Formation : {assessment.formation_id} — {assessment.formation_name}")
    print(f"Score     : {assessment.adjusted_score:.1f} / 100  (raw {assessment.raw_score:.1f})")
    print(f"Category  : {assessment.category.value}")
    print(f"Decision  : {assessment.recommendation.value}")
    print(f"Confidence: {assessment.confidence_level}")
    if assessment.hard_stops_triggered:
        print(f"Hard stops: {', '.join(assessment.hard_stops_triggered)}")
    if assessment.dominant_limiting_factors:
        print(f"Limiting  : {', '.join(assessment.dominant_limiting_factors)}")


def _write_report(assessments: list[StorageAssessment], fmt: str, output: str | None) -> None:
    """Write or print a report in the requested format.

    Args:
        assessments: One or more completed assessments (Excel covers all;
            JSON and PDF use the first).
        fmt: One of ``json``, ``excel``, or ``pdf``.
        output: Destination file path, or ``None`` to write JSON to stdout.

    """
    if fmt == "excel":
        data = build_excel(assessments)
    elif fmt == "pdf":
        data = build_pdf(assessments[0])
    else:
        data = build_json(assessments[0])

    if output is None:
        if fmt == "json":
            sys.stdout.write(data.decode("utf-8") + "\n")
        else:
            print(f"Error: --output is required for {fmt} reports.", file=sys.stderr)
            raise SystemExit(2)
    else:
        Path(output).write_bytes(data)
        print(f"Wrote {fmt} report to {output}")


def _cmd_assess(args: argparse.Namespace) -> int:
    """Run the ``assess`` subcommand."""
    cfg = _load_config(args.config)
    payload = _read_json(args.input)
    if not isinstance(payload, dict):
        print("Error: assess expects a single JSON object.", file=sys.stderr)
        return 2
    formation = FormationData.model_validate(payload)
    assessment = run_assessment(formation, cfg)

    if args.format:
        _write_report([assessment], args.format, args.output)
    else:
        _print_summary(assessment)
    return 0


def _cmd_batch(args: argparse.Namespace) -> int:
    """Run the ``batch`` subcommand."""
    cfg = _load_config(args.config)
    payload = _read_json(args.input)
    if not isinstance(payload, list):
        print("Error: batch expects a JSON array of objects.", file=sys.stderr)
        return 2
    formations = [FormationData.model_validate(item) for item in payload]
    assessments = run_batch_assessment(formations, cfg)

    if args.format:
        _write_report(assessments, args.format, args.output)
    else:
        for rank, assessment in enumerate(assessments, start=1):
            print(
                f"{rank:>2}. {assessment.adjusted_score:5.1f}  "
                f"{assessment.category.value:<10}  "
                f"{assessment.formation_id} — {assessment.formation_name}"
            )
    return 0


def _cmd_config(args: argparse.Namespace) -> int:
    """Run the ``config`` subcommand."""
    cfg = _load_config(args.config)
    weights = cfg.weights["component_weights"]
    print("Active configuration")
    print("Component weights:")
    for name, weight in weights.items():
        print(f"  {name:<14}: {weight:.2f}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="cssd",
        description="CO₂ Storage Screening Dashboard — command-line interface.",
    )
    parser.add_argument("--version", action="version", version=f"cssd {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def _add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("input", help="Path to input JSON file, or '-' for stdin.")
        p.add_argument("--config", help="Custom config directory (defaults to packaged config).")
        p.add_argument(
            "--format",
            choices=["json", "excel", "pdf"],
            help="Emit a report instead of a text summary.",
        )
        p.add_argument("-o", "--output", help="Output file path for the report.")

    p_assess = sub.add_parser("assess", help="Screen a single formation.")
    _add_common(p_assess)
    p_assess.set_defaults(func=_cmd_assess)

    p_batch = sub.add_parser("batch", help="Screen and rank a portfolio.")
    _add_common(p_batch)
    p_batch.set_defaults(func=_cmd_batch)

    p_config = sub.add_parser("config", help="Print active configuration summary.")
    p_config.add_argument("--config", help="Custom config directory.")
    p_config.set_defaults(func=_cmd_config, input=None, format=None, output=None)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point.

    Args:
        argv: Optional argument vector (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code (0 on success, non-zero on error).

    """
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        result: int = args.func(args)
        return result
    except FileNotFoundError as exc:
        print(f"Error: file not found: {exc.filename}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"Error: invalid JSON: {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        print(f"Error: invalid formation data:\n{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
