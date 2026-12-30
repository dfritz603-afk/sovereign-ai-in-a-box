"""Regression checks for competing evidence and library changes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from sovereign.documents import BUNDLED, publish
from sovereign.retrieval import retrieve
from sovereign.server import answer


class EvidenceBoundaries(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / 'a.md'

    def test_definition_not_excluded_by_three_slogans(self):
        fact = 'Arc Box is a device for measuring rainfall.'
        self.file.write_text('Arc Box is a breakthrough. Arc Box is a revolution. '
                             'Arc Box is a milestone. ' + fact)
        self.assertEqual([h['quote'] for h in retrieve(self.root, 'What is Arc Box?')], [fact])

    def test_wrong_entity_under_heading_never_reaches_model(self):
        self.file.write_text('# Arc Box\nRed Case is an entirely different product. It operates on batteries.')
        model = Mock()
        model.complete.return_value = '[1]'
        self.assertEqual(answer(model, self.root, 'Summarize Arc Box', retrieve)[1], [])
        model.complete.assert_not_called()

    def test_noun_phrase_survives_vague_purpose_clause(self):
        fact = 'Arc Box is a digital rain gauge.'
        self.file.write_text('Arc Box is a breakthrough for everyone. ' + fact)
        self.assertEqual(retrieve(self.root, 'What is Arc Box?')[0]['quote'], fact)

    def test_demonstrative_can_introduce_another_subject(self):
        self.file.write_text('# Arc Box\nThis Red Case operates on batteries.')
        model = Mock()
        self.assertEqual(answer(model, self.root, 'Summarize Arc Box', retrieve)[1], [])
        model.complete.assert_not_called()

    def test_readiness_uses_expected_file_even_with_duplicate(self):
        for name in (BUNDLED[0], 'a.md', 'b.md', 'c.md'):
            (self.root / name).write_text('Moss Bell is a marker for field trials.')
        hits = retrieve(self.root, 'What is Moss Bell?', source=BUNDLED[0])
        self.assertEqual([h['file'] for h in hits], [BUNDLED[0]])

    def test_case_variants_of_bundled_names_are_reserved(self):
        for name in BUNDLED:
            with self.assertRaises(FileExistsError):
                publish(self.root, {'name': name.swapcase(), 'data_base64': 'YWJj'})
        self.assertEqual(list(self.root.iterdir()), [])
