import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from corpusdedupe.cli import main
from corpusdedupe.dedupe import (
    Paragraph,
    dedupe_paragraphs,
    jaccard,
    load_corpus,
    make_shingles,
    split_paragraphs,
)


class ParagraphParsingTest(unittest.TestCase):
    def test_split_paragraphs_collapses_blank_lines(self):
        text = 'First line\ncontinues\n\n\nSecond paragraph\n\n'
        self.assertEqual(split_paragraphs(text), ['First line continues', 'Second paragraph'])

    def test_split_paragraphs_skips_empty_input(self):
        self.assertEqual(split_paragraphs('\n \n\n'), [])


class ShingleTest(unittest.TestCase):
    def test_empty_text_has_no_shingles(self):
        self.assertEqual(make_shingles('...', 3), frozenset())

    def test_short_text_hashes_as_one_shingle(self):
        self.assertEqual(len(make_shingles('one two', 5)), 1)

    def test_shingle_size_changes_hash_count(self):
        text = 'alpha beta gamma delta epsilon'
        self.assertEqual(len(make_shingles(text, 3)), 3)
        self.assertEqual(len(make_shingles(text, 5)), 1)

    def test_jaccard_bounds(self):
        left = make_shingles('alpha beta gamma', 2)
        right = make_shingles('alpha beta gamma', 2)
        other = make_shingles('completely different words', 2)
        self.assertEqual(jaccard(left, right), 1.0)
        self.assertEqual(jaccard(left, other), 0.0)


class DedupeTest(unittest.TestCase):
    def test_exact_duplicate_is_dropped(self):
        first = Paragraph('a.txt', 1, 'alpha beta gamma delta')
        second = Paragraph('b.txt', 1, 'alpha beta gamma delta')
        result = dedupe_paragraphs([first, second], shingle_size=2, threshold=0.9)
        self.assertEqual(result.kept, [first])
        self.assertEqual(len(result.dropped), 1)
        self.assertEqual(result.dropped[0].match, first)

    def test_different_paragraph_is_kept(self):
        first = Paragraph('a.txt', 1, 'alpha beta gamma delta')
        second = Paragraph('b.txt', 1, 'one two three four')
        result = dedupe_paragraphs([first, second], shingle_size=2, threshold=0.9)
        self.assertEqual(len(result.kept), 2)
        self.assertEqual(result.dropped, [])

    def test_threshold_can_be_relaxed(self):
        first = Paragraph('a.txt', 1, 'red green blue yellow black')
        second = Paragraph('b.txt', 1, 'red green blue yellow white')
        strict = dedupe_paragraphs([first, second], shingle_size=2, threshold=1.0)
        relaxed = dedupe_paragraphs([first, second], shingle_size=2, threshold=0.6)
        self.assertEqual(len(strict.kept), 2)
        self.assertEqual(len(relaxed.dropped), 1)

    def test_bad_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            dedupe_paragraphs([], threshold=1.5)


class CorpusLoadingTest(unittest.TestCase):
    def test_load_corpus_reads_txt_files_in_order(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'b.txt').write_text('Second file\n\nAnother paragraph\n', encoding='utf-8')
            (root / 'a.txt').write_text('First file\n', encoding='utf-8')
            (root / 'ignore.md').write_text('not read\n', encoding='utf-8')
            paragraphs, files = load_corpus(root)
        self.assertEqual(files, 2)
        self.assertEqual([item.source for item in paragraphs], ['a.txt', 'b.txt', 'b.txt'])
        self.assertEqual(paragraphs[0].text, 'First file')


class CliTest(unittest.TestCase):
    def test_cli_writes_json_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('same words here now\n\nsame words here now\n', encoding='utf-8')
            report = Path(temp) / 'report.json'
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main([str(root), '--shingle', '2', '--threshold', '0.9', '--json-out', str(report)])
            payload = json.loads(report.read_text(encoding='utf-8'))
        self.assertEqual(code, 0)
        self.assertIn('dropped 1', stdout.getvalue())
        self.assertEqual(payload['scanned_files'], 1)
        self.assertEqual(len(payload['dropped']), 1)
