"""Run with python3 -B -m unittest discover -s app."""
import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from sovereign import documents, retrieval, server


class AppTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.quote = 'Granite escalates after 47 minutes.'
        self.payload = dict(name='note.md', data_base64=base64.b64encode(self.quote.encode()).decode())
        documents.publish(self.root, self.payload)

    def test_document_lifecycle(self):
        with self.assertRaises(FileExistsError):
            documents.publish(self.root, self.payload)
        self.assertEqual(documents.preview_document(self.root, 'note.md'), self.payload)
        documents.remove_document(self.root, 'note.md')
        self.assertFalse(list(self.root.iterdir()))

    @patch.dict(os.environ, SCOUT_BGE_DIR='')
    def test_verbatim_answer(self):
        hits = retrieval.retrieve(self.root, 'Granite escalation')
        provider = Mock()
        provider.complete.return_value = '1'
        answer, citations = server.select(provider, 'Granite escalation', hits)
        self.assertEqual(answer, self.quote + ' [1]')
        self.assertEqual(citations, [dict(file='note.md', page=1, quote=self.quote, context=self.quote)])
        self.assertEqual(retrieval.retrieve(self.root, 'Granite budget'), [])

    def test_abstain(self):
        provider = Mock()
        hit = dict(file='note.md', page=1, quote=self.quote, context='different')
        self.assertEqual(server.select(provider, 'When?', [hit])[1], [])
        provider.complete.assert_not_called()
        provider.complete.return_value = 'maybe'
        hit['context'] = self.quote
        self.assertEqual(server.select(provider, 'When?', [hit])[1], [])
        provider.complete.assert_called_once()
