import tempfile
import unittest
from pathlib import Path
from sovereign.retrieval import retrieve


class RecordID(unittest.TestCase):
    def test_metadata_is_part_of_quote_only_for_same_record(self):
        text = 'Memo • FT-711-03 • rev 1\n\nThe ferry departs from Oak Dock at noon.'
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'notice.md'
            path.write_text(text)
            question = 'In FT-711-03, where does the ferry leave from?'
            self.assertIn(text, [h['quote'] for h in retrieve(Path(root), question)])
            for other in ('FT-711-04', 'GT-711-03'):
                self.assertFalse(retrieve(Path(root), question.replace('FT-711-03', other)))
            path.write_text(text.replace('The ferry', 'FT-711-04: The ferry'))
            self.assertFalse(any('Oak Dock' in h['quote'] for h in retrieve(Path(root), question)))
