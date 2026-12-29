import unittest
from console import supported, question


class ConsoleTest(unittest.TestCase):
    def test_quote(self):
        facts = 'Copper Falcon 731 and 47 minutes'
        result = {'choices':[{'message':{'content':facts}}], 'citations':[{'file':'GR-2026-042.md', 'quote':facts}]}
        self.assertTrue(supported(result, facts))
        self.assertFalse(supported(result, 'another document'))
        result['citations'][0]['file'] = 'other.md'
        self.assertFalse(supported(result, facts))
        result['citations'] = []
        self.assertFalse(supported(result, facts))

    def test_commands(self):
        self.assertIsNone(question('sh'))
        self.assertIsNone(question('ask ' + 'a'*513))
        self.assertEqual(question('ask What?'), 'What?')
        self.assertIn('Granite', question('test'))
