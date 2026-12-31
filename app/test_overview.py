"""Overview responses must be composed entirely of approved, cited source text."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from sovereign.server import answer
from sovereign.retrieval import retrieve


class OverviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.text = ("# North Jetty\nNorth Jetty is a terminal for coastal ferries.\n"
                     "North Jetty closes for repairs each Sunday.\n"
                     "# South Jetty\nSouth Jetty opens to the public on Sundays.")
        (self.root / 'ports.md').write_text(self.text)
        self.model = Mock()

    def ask(self, question, choice):
        self.model.complete.return_value = choice
        return answer(self.model, self.root, question, retrieve)

    def test_cited_summary(self):
        text, citations = self.ask('Summarize North Jetty.', '[1,2]')
        self.assertEqual(len(citations), 2)
        self.assertNotIn('South Jetty', text)
        for i, hit in enumerate(citations, 1):
            self.assertIn(hit['quote'], self.text)
            self.assertIn(hit['quote'], hit['context'])
            self.assertIn(f"{hit['quote']} [{i}]", text)
            self.assertEqual((hit['file'], hit['page']), ('ports.md', 1))

    def test_layout_whitespace_only_reflowed_for_model(self):
        raw = 'North Jetty requires a boarding\npass for departure.'
        with unittest.mock.patch('sovereign.semantic.overview_candidates', return_value=[
                dict(file='ports.pdf', page=2, quote=raw, context=raw)]):
            text, refs = self.ask('Summarize North Jetty', '[1]')
        prompt = json.loads(self.model.complete.call_args.kwargs['messages'][0]['content'])
        self.assertEqual(prompt['passages']['1'], ' '.join(raw.split()))
        self.assertEqual(refs[0]['quote'], raw)
        self.assertEqual(text, raw + ' [1]')

    def test_only_model_approved_complementary_facts_are_added(self):
        for decision, count in [('1', 2), ('0', 1), ('maybe', 1)]:
            with self.subTest(decision=decision):
                self.model.complete.side_effect = ['[2]', decision]
                _, hits = self.ask('Summarize North Jetty', '[2]')
                self.assertEqual(len(hits), count)
                self.assertIn('Sunday', hits[0]['quote'])
                first, second = self.model.complete.call_args_list[-2:]
                self.assertLessEqual(second.kwargs['timeout_seconds'], first.kwargs['timeout_seconds'])

    def test_invalid_evidence(self):
        for result in ('[]', '[1,99]', '[true]', '1', '[1,1]', 'invented', None):
            with self.subTest(result=result):
                self.assertEqual(self.ask('Give me a summary of North Jetty', result),
                                 ("I couldn't find an answer in the documents.", []))

    def test_unrelated_summary(self):
        self.assertEqual(self.ask('Summarize East Jetty', '[1]')[1], [])
        self.model.complete.assert_not_called()

    def test_named_file(self):
        text, hits = self.ask('Summarize ports.md', '[1]')
        self.assertIn(hits[0]['quote'], text)
        prompt = json.loads(self.model.complete.call_args.kwargs['messages'][0]['content'])
        self.assertEqual(prompt['subject'], 'ports.md')

    def test_competing_sources(self):
        (self.root / 'other.md').write_text('North Jetty is a coffee shop in Bergen.')
        self.assertEqual(self.ask('Summarize North Jetty', '[1]')[1], [])

    def test_specific_question_does_not_become_summary(self):
        _, refs = self.ask('What is the North Jetty annual budget?', '0')
        self.assertEqual(refs, [])
