'''Paragraph near-duplicate detection using hashed word shingles.'''

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

TOKEN_RE = re.compile(r'[a-z0-9]+')


@dataclass(frozen=True)
class Paragraph:
    source: str
    index: int
    text: str


@dataclass(frozen=True)
class Duplicate:
    paragraph: Paragraph
    match: Paragraph
    score: float


@dataclass(frozen=True)
class DedupeResult:
    kept: list[Paragraph]
    dropped: list[Duplicate]


def normalize_tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def shingle_hash(words: tuple[str, ...]) -> int:
    payload = ' '.join(words).encode('utf-8')
    digest = hashlib.blake2b(payload, digest_size=8).digest()
    return int.from_bytes(digest, 'big')


def make_shingles(text: str, size: int) -> frozenset[int]:
    if size < 1:
        raise ValueError('shingle size must be at least 1')
    words = normalize_tokens(text)
    if not words:
        return frozenset()
    if len(words) <= size:
        return frozenset({shingle_hash(tuple(words))})
    hashes = {
        shingle_hash(tuple(words[index : index + size]))
        for index in range(len(words) - size + 1)
    }
    return frozenset(hashes)


def split_paragraphs(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            current.append(stripped)
        elif current:
            blocks.append(' '.join(current))
            current = []
    if current:
        blocks.append(' '.join(current))
    return blocks


def load_corpus(root: Path) -> tuple[list[Paragraph], int]:
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(str(root))
    paragraphs: list[Paragraph] = []
    files = 0
    for path in sorted(root.rglob('*.txt')):
        if not path.is_file():
            continue
        files += 1
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        for index, paragraph in enumerate(split_paragraphs(text), start=1):
            paragraphs.append(Paragraph(relative, index, paragraph))
    return paragraphs, files


def jaccard(left: frozenset[int], right: frozenset[int]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def dedupe_paragraphs(
    paragraphs: list[Paragraph], shingle_size: int = 5, threshold: float = 0.9
) -> DedupeResult:
    if not 0.0 <= threshold <= 1.0:
        raise ValueError('threshold must be between 0.0 and 1.0')
    kept: list[Paragraph] = []
    kept_shingles: list[frozenset[int]] = []
    dropped: list[Duplicate] = []
    for paragraph in paragraphs:
        shingles = make_shingles(paragraph.text, shingle_size)
        if not shingles:
            continue
        for prior, prior_shingles in zip(kept, kept_shingles):
            score = jaccard(shingles, prior_shingles)
            if score >= threshold:
                dropped.append(Duplicate(paragraph, prior, score))
                break
        else:
            kept.append(paragraph)
            kept_shingles.append(shingles)
    return DedupeResult(kept=kept, dropped=dropped)


def result_report(result: DedupeResult, scanned_files: int) -> dict[str, object]:
    return {
        'scanned_files': scanned_files,
        'kept': [
            {'source': item.source, 'paragraph': item.index}
            for item in result.kept
        ],
        'dropped': [
            {
                'source': item.paragraph.source,
                'paragraph': item.paragraph.index,
                'match_source': item.match.source,
                'match_paragraph': item.match.index,
                'score': round(item.score, 4),
            }
            for item in result.dropped
        ],
    }
