# corpus-near-deduper

Drop near-duplicate paragraphs from a text corpus before you train or index it.

## Quick start

python -m corpusdedupe.cli corpus/ --shingle 5 --threshold 0.9

Sample run:

$ python -m corpusdedupe.cli corpus/ --shingle 5 --threshold 0.9
scanned 42 paragraphs in 6 files
kept 31, dropped 11 near-duplicates
corpus/notes.txt:12 ~ corpus/intro.txt:4 (0.93)
corpus/faq.txt:7 ~ corpus/faq.txt:2 (0.91)

## Exit codes

| code | meaning |
| --- | --- |
| `0` | scan completed |
| `1` | corpus directory missing |
| `2` | invalid flags |

## What it does

- reads every `*.txt` file under the corpus root, sorted by path
- splits files on blank lines into paragraph records
- lowercases and tokenizes words, then hashes overlapping word shingles
- compares each paragraph against the paragraphs already kept
- drops a paragraph when Jaccard similarity meets or beats `--threshold`
- keeps the first occurrence in path/paragraph order

The default shingle size is 5 words. Lower values catch more paraphrase; higher values stick closer to literal overlap.

## Options

| flag | default | meaning |
| --- | --- | --- |
| `--shingle` | `5` | words per shingle |
| `--threshold` | `0.9` | Jaccard cutoff in `0.0..1.0` |
| `--json-out` | none | write a JSON report to this path |

Example JSON report:

python -m corpusdedupe.cli corpus/ --shingle 4 --threshold 0.85 --json-out report.json

The report has `kept` and `dropped` arrays. Each dropped entry points at the earlier paragraph that matched it.

## Layout

```
corpusdedupe/
  cli.py       argument parsing and console output
  dedupe.py    paragraph loading, shingles, similarity
tests/
  test_dedupe.py
```

## Development

python -m unittest discover -s tests
python -m compileall -q corpusdedupe tests

No third-party packages. Python 3.10+.

## Caveats

- paragraph boundaries are blank lines, not NLP sentence splitting
- Jaccard on shingles is fast and explainable, not semantic
- the first paragraph in sorted path order wins ties
- very short paragraphs can look similar because they have few shingles
