import unittest

from corpusdedupe.dedupe import Paragraph, dedupe_paragraphs


class ThresholdEdgeTest(unittest.TestCase):
    def test_threshold_zero_drops_after_first(self):
        paragraphs = [
            Paragraph('a.txt', 1, 'alpha beta'),
            Paragraph('b.txt', 1, 'gamma delta'),
        ]
        result = dedupe_paragraphs(paragraphs, shingle_size=2, threshold=0.0)
        self.assertEqual(len(result.kept), 1)
        self.assertEqual(len(result.dropped), 1)

    def test_threshold_one_keeps_near_duplicates(self):
        paragraphs = [
            Paragraph('a.txt', 1, 'alpha beta gamma'),
            Paragraph('b.txt', 1, 'alpha beta delta'),
        ]
        result = dedupe_paragraphs(paragraphs, shingle_size=2, threshold=1.0)
        self.assertEqual(len(result.kept), 2)
        self.assertEqual(result.dropped, [])
