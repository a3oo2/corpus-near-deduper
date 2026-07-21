'''Command line entry point for corpusdedupe.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dedupe import dedupe_paragraphs, load_corpus, result_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='corpusdedupe',
        description='Drop near-duplicate paragraphs using hashed word shingles.',
    )
    parser.add_argument('corpus', type=Path, help='directory containing .txt files')
    parser.add_argument('--shingle', type=int, default=5, help='words per shingle')
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.9,
        help='Jaccard cutoff between 0.0 and 1.0',
    )
    parser.add_argument('--json-out', type=Path, help='write a JSON report here')
    return parser


def validate_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.shingle < 1:
        parser.error('--shingle must be at least 1')
    if not 0.0 <= args.threshold <= 1.0:
        parser.error('--threshold must be between 0.0 and 1.0')


def run(args: argparse.Namespace) -> int:
    paragraphs, files = load_corpus(args.corpus)
    result = dedupe_paragraphs(paragraphs, args.shingle, args.threshold)
    print(f'scanned {len(paragraphs)} paragraphs in {files} files')
    print(f'kept {len(result.kept)}, dropped {len(result.dropped)} near-duplicates')
    for duplicate in result.dropped[:10]:
        print(
            f'{duplicate.paragraph.source}:{duplicate.paragraph.index} ~ '
            f'{duplicate.match.source}:{duplicate.match.index} '
            f'({duplicate.score:.2f})'
        )
    if len(result.dropped) > 10:
        print(f'... {len(result.dropped) - 10} more')
    if args.json_out:
        payload = json.dumps(result_report(result, files), indent=2) + '\n'
        args.json_out.write_text(payload, encoding='utf-8')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    validate_args(args, parser)
    try:
        return run(args)
    except FileNotFoundError as exc:
        print(f'corpus not found: {exc}', file=sys.stderr)
        return 1
