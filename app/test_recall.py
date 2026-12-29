"""Candidate recall only; the answer provider still decides support."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sovereign.retrieval import retrieve


@patch.dict(os.environ, SCOUT_BGE_DIR='local')
class RecallTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def quotes(self, text, question, semantic=False):
        (self.root / 'notes.md').write_bytes(text.encode())
        with patch('sovereign.semantic.fallback', side_effect=lambda d, q, hits, n:
                   hits[:1] if semantic else []):
            hits = retrieve(self.root, question)
        for hit in hits:
            self.assertIn(hit['quote'], text)
            self.assertIn(hit['quote'], hit['context'])
            self.assertLessEqual(len(hit['quote']), 360)
        return [hit['quote'] for hit in hits]

    def test_entity_rescue_without_embedding_match(self):
        text = 'Station Ash uses channel nine. Station Ash rendezvous point is Blue Lake.'
        quotes = self.quotes(text, 'Where should Station Ash staff meet?')
        self.assertIn('Station Ash rendezvous point is Blue Lake.', quotes)
        self.assertEqual(self.quotes(text, 'Where should Station Oak staff meet?'), [])

    def test_paraphrased_pair_beats_partial(self):
        pair = 'For Station Ash, send parcels to Gate Two.  Jo Reed collects parcels there.'
        self.assertEqual(self.quotes(pair + ' Other details follow.',
                         'Where do parcels go for Station Ash and who collects them?', True), [pair])

    def test_secondary_paragraph(self):
        body = 'Enter visits in the register. The manager approves entries.'
        for prefix in ('# Station Ash | Instructions', 'Station Ash opens at dawn.'):
            text = prefix + '\r\n\r\n' + body
            self.assertEqual(self.quotes(text,
                'Where do I log Station Ash visits and who approves entries?')[0], text)

    def test_subject_change_and_bounds(self):
        for gap in ('Station Elm opens at noon.', '# Station Elm', 'x' * 360):
            text = '# Station Ash\n\n' + gap + '\n\nThe manager approves entries.'
            self.assertFalse(any('approves' in q for q in self.quotes(text,
                             'Who approves entries at Station Ash?')))

    def test_single_stays_minimal(self):
        single = 'Station Ash stores parcels for six days.'
        self.assertEqual(self.quotes(single + ' The manager collects parcels.',
                         'How long does Station Ash retain parcels?'), [single])

    @patch.dict(os.environ, SCOUT_BGE_DIR='')
    def test_repeated_subject_and_paraphrase(self):
        text = 'Station Ash issues green badges. Station Ash opens at noon.'
        self.assertEqual(self.quotes(text,
            'Which badges do I get at Station Ash and when does it open?'), [text])

    def test_qualifiers_survive_entity_rescue(self):
        self.assertEqual(self.quotes('Station Ash has five gates.',
                         'Where is gate 7 at Station Ash?'), [])

    def test_new_subject_does_not_inherit_heading(self):
        text = '# Station Ash\n\nBirch approves expenses.'
        self.assertFalse(any('Birch' in q for q in self.quotes(text,
                         'Who approves expenses at Station Ash?')))

    def test_command_is_not_the_subject(self):
        fact = 'Station Ash follows the blue handbook.'
        text = 'Station Elm follows a different handbook. ' + fact
        self.assertEqual(self.quotes(text, 'Explain Station Ash procedures', True), [fact])

    def test_title_case_keeps_initial_subject(self):
        fact = 'Station Ash follows the blue handbook.'
        self.assertEqual(self.quotes(fact, 'Station Ash Procedures'), [fact])

    def test_unconfirmed_subject_keeps_ordinary_semantic_matches(self):
        text = 'The depot follows the blue handbook.'
        question = 'Explain Station Ash procedures'
        self.assertEqual(self.quotes(text, question, True), [text])
        self.assertEqual(self.quotes(text, question), [])

    def test_determiner_does_not_hide_a_new_subject(self):
        question = 'Who approves expenses at Station Ash?'
        for noun in ('The Birch office', 'A Maple supervisor', 'This Elm branch'):
            with self.subTest(noun=noun):
                text = '# Station Ash\n\n' + noun + ' approves expenses.'
                self.assertEqual(self.quotes(text, question, True), [])
        for noun in ('The manager', 'Its supervisor', 'The Ash office'):
            with self.subTest(noun=noun):
                text = '# Station Ash\n\n' + noun + ' approves expenses.'
                self.assertEqual(self.quotes(text, question, True), [text])

    def test_question_focus_breaks_equal_overlap(self):
        text = 'Station Ash tracks local orders. Station Ash stores orders in warehouse South.'
        quotes = self.quotes(text, 'Which warehouse holds Station Ash local orders?')
        self.assertIn('warehouse South', quotes[0])
