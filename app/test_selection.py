import json
import unittest
from unittest.mock import Mock

from sovereign.server import select


def hit(quote):
    return dict(file="schedule.md", page=1, quote=quote, context=quote)


class SelectionTests(unittest.TestCase):
    question = "When and where does the workshop start?"
    answer = hit("The workshop starts at noon. It takes place in the library.")
    other = hit("The lecture starts at nine in the auditorium.")

    def test_first_accepted_passage_is_final(self):
        provider = Mock()
        provider.complete.side_effect = [" 1\n", "invalid"]
        result = select(provider, self.question, [self.answer, self.other])
        self.assertEqual(result, (self.answer["quote"] + " [1]", [self.answer]))
        provider.complete.assert_called_once()

    def test_rejection_advances_to_next_passage(self):
        provider = Mock()
        provider.complete.side_effect = ["0", "1"]
        _, citations = select(provider, self.question, [self.other, self.answer])
        self.assertEqual(citations, [self.answer])
        prompts = [json.loads(call.kwargs["messages"][0]["content"])
                   for call in provider.complete.call_args_list]
        self.assertEqual(prompts, [dict(question=self.question, passage=h["quote"])
                                   for h in (self.other, self.answer)])

    def test_conflicting_full_support_is_visible(self):
        provider = Mock()
        provider.complete.side_effect = ['1', '1']
        hits = [hit('Workshop time: noon.'), hit('Workshop time: midnight.')]
        text, citations = select(provider, 'Workshop time?', hits)
        self.assertIn('may conflict', text)
        self.assertEqual(citations, hits)

    def test_matching_text_never_overrides_model(self):
        for decision in ("0", "1 or 0", "", None, 1):
            with self.subTest(decision=decision):
                provider = Mock()
                provider.complete.return_value = decision
                text, citations = select(provider, self.question, [self.answer])
                provider.complete.assert_called_once()
                self.assertNotIn(self.answer["quote"], text)
                self.assertEqual(citations, [])

    def test_malformed_decision_stops_selection(self):
        provider = Mock()
        provider.complete.side_effect = ["1.", "1"]
        self.assertEqual(select(provider, self.question, [self.other, self.answer])[1], [])
        provider.complete.assert_called_once()
