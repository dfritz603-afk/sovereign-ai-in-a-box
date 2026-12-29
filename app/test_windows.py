import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sovereign.retrieval import retrieve


@patch.dict(os.environ, SCOUT_BGE_DIR='')
class WindowTests(unittest.TestCase):
    question = 'What is the Station Cedar call sign and response time?'
    first = 'Station Cedar call sign is Echo.'
    last = 'The response time is ten seconds.'

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def quotes(self, text, question=None):
        (self.root / 'guide.md').write_text(text)
        hits = retrieve(self.root, question or self.question)
        for hit in hits:
            self.assertIn(hit['quote'], hit['context'])
            self.assertIn(hit['quote'], text)
        return [hit['quote'] for hit in hits]

    def test_verbatim_minimal_window(self):
        pair = self.first + '  \r\n ' + self.last
        self.assertEqual(self.quotes('Introduction. ' + pair + ' Notes follow.'), [pair])
        triple = pair + ' Its frequency is 100 MHz.'
        self.assertEqual(self.quotes(triple, self.question + ' And frequency?'), [triple])

    def test_boundaries(self):
        for gap in ('\n  \n', ' Unrelated text. ', ' Station Birch ', ' Birch '):
            with self.subTest(gap=gap):
                self.assertEqual(self.quotes(self.first + gap + self.last), [])

    def test_changed_subject_in_either_direction(self):
        wrong = self.first.replace('Cedar', 'Birch')
        self.assertEqual(self.quotes(wrong + ' Station Cedar response time is five seconds.'), [])
        self.assertEqual(self.quotes(self.first + ' The response time for Station Birch is five seconds.'), [])
        self.assertEqual(self.quotes(self.first + ' The response time for Birch is five seconds.'), [])

    def test_complete_sentences_and_conflicts(self):
        single = self.first[:-1] + ' and response time is ten seconds.'
        other = single.replace('ten', 'six')
        self.assertEqual(self.quotes(self.first + ' ' + single + ' ' + other), [single, other])

    def test_complete_evidence_excludes_semantic_partials(self):
        pair = self.first + ' ' + self.last
        single = self.first[:-1] + ' and response time is six seconds.'
        with patch.dict(os.environ, SCOUT_BGE_DIR='mock'), patch('sovereign.semantic.fallback') as fallback:
            self.assertEqual(self.quotes(pair + ' ' + single + ' Station Birch uses Delta.'),
                             [single, pair])
            fallback.assert_not_called()
            fallback.return_value = []
            self.quotes(self.first)
            fallback.assert_called_once()
