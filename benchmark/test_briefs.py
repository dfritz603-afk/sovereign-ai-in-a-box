"""Require complementary, verbatim evidence from the technical fixture."""
import unittest

from briefs import CASES, grade


class SummaryGrading(unittest.TestCase):
    case = next(case for case in CASES if case[0].startswith('Summarize '))
    first, second = case[3]
    first += '.'
    second = second.replace('TLS 1.3', 'TLS\n1.3') + '.'

    def check(self, *quotes):
        answer = '\n'.join(f'{quote} [{i}]' for i, quote in enumerate(quotes, 1))
        refs = [dict(file=self.case[1], page=self.case[2], quote=q, context=q) for q in quotes]
        return grade(self.case, answer, refs)

    def test_raw_distinct(self):
        self.assertEqual(self.check(self.first, self.second), [])

    def test_no_reflow(self):
        self.assertTrue(self.check(self.first, self.second.replace('\n', ' ')))

    def test_no_punctuation_variants(self):
        merged = self.first + ' ' + self.second
        self.assertTrue(self.check(merged, merged.rstrip('.')))

    def test_max_three(self):
        self.assertIn('too many summary passages', self.check(self.first, self.second,
                                                              self.first[:-1], self.second[:-1]))
