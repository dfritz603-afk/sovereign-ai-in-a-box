"""Fictional pages; extraction is mocked, ranking and slicing are real."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sovereign.retrieval import retrieve


@patch.dict(os.environ, SCOUT_BGE_DIR='')
class DefinitionTests(unittest.TestCase):
    def first(self, question, *pages):
        with TemporaryDirectory() as tmp, patch('sovereign.retrieval._pages', return_value=pages):
            (Path(tmp) / 'guide.pdf').touch()
            hit = retrieve(Path(tmp), question, limit=1)[0]
        self.assertIn(hit['quote'], pages[hit['page'] - 1])
        self.assertIn(hit['quote'], hit['context'])
        self.assertLessEqual(len(hit['quote']), 360)
        return hit['page'], hit['quote']

    def test_expansion_preserves_wraps_and_page(self):
        for opening in ('(', '\ue081'):
            with self.subTest(opening=opening):
                fact = (f'Harbor Light Mapper {opening}HL\r\n Mapper) is a variant of the coastal atlas,\r\n'
                        '  adapted for night sailing.')
                self.assertEqual(self.first('What is HL Mapper?',
                    'See HL Mapper.', 'Overview.  ' + fact + ' Read on.',
                    'HL Mapper is the key to success.'), (2, fact))

    def test_title_does_not_consume_the_following_definition(self):
        fact = 'Amber Bridge is a portable crossing for small streams.'
        self.assertEqual(self.first('What is Amber Bridge?',
            'See Amber Bridge.', '# Amber Bridge\n\n' + fact), (2, fact))

    def test_expansion_can_wrap_before_alias(self):
        fact = 'Cloud Basket Recorder\n(CBR) is a device for tracking rainfall.'
        self.assertEqual(self.first('What is CBR?', 'Try CBR. ' + fact), (1, fact))

    def test_no_inheritance_across_paragraph_or_new_subject(self):
        fact = '## Blue Coil\n\nIt is an insulated wire for submerged instruments.'
        self.assertEqual(self.first('What is Blue Coil?',
            'Blue Coil\n\nis a toy.', '# Blue Coil\n\nRed Coil is a toy.',
            '## Blue Coil\n\nA Copper Coil is a toy.', fact), (4, fact))

    def test_natural_definitions(self):
        for predicate in ('refers to a woven shelter for orchard seedlings',
                          'means a portable frame for growing vines',
                          'is an adjustable canopy for protecting fruit',
                          'is designed to keep hail off tender shoots'):
            fact = 'Pearl Arch ' + predicate + '.'
            self.assertEqual(self.first('What is Pearl Arch?',
                'Pearl Arch is the future. Try Pearl Arch. ' + fact), (1, fact))

    def test_explanatory_language_beats_generic_classification(self):
        fact = 'Coral Loop is defined as a route linking offshore buoys.'
        self.assertEqual(self.first('What does Coral Loop mean?',
            'Coral Loop is a breakthrough. ' + fact), (1, fact))

    def test_definition_request(self):
        fact = 'Moon Thread is a cord spun from silver grass.'
        self.assertEqual(self.first('Define Moon Thread.', 'See Moon Thread. ' + fact), (1, fact))

    def test_heading_supplies_subject_only_to_its_own_body(self):
        for body in ('It is a hand crank for shallow wells.', 'A hand crank for shallow wells.'):
            fact = '## Moss Wheel\n\n' + body
            self.assertEqual(self.first('What is Moss Wheel?',
                'See Moss Wheel.\n# Moss Wheel\n\nMoss Bell is a chime.',
                '# Moss Wheel\n# Moss Bell\nIt is a chime.', fact + ' Available now.'), (3, fact))

    def test_wrong_subject_is_not_a_definition(self):
        fact = 'Frost Kite is a wind gauge made of silk.'
        self.assertEqual(self.first('What is Frost Kite?',
            'Frost Kite Plus is a toy. For Frost Kite, Reed is a color. ' + fact), (1, fact))
