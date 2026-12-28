"""Exercise both output formats with an offline schedule."""

import json
import unittest
from unittest.mock import mock_open, patch

from src.scrapeskisite import scrape


SCHEDULE = """<meta charset="utf-8">
<div class="programgl_data">Saturday</div>
<div class="programgl_pole1">
  <div class="programgl_czas"> 12:00 </div>
  <div class="programgl_impreza">Wisła</div>
  <div class="programgl_wydarzenie">Qualifying</div>
</div>
<div class="programgl_pole2"><div class="programgl_czas">16:00</div></div>
<div class="programgl_data">Sunday</div>
<div class="programgl_pole1"><div class="programgl_czas">13:00</div></div>
"""


class TestOutput(unittest.TestCase):
    """Check the files written by the scraper."""

    def save(self, html, **options):
        """Return the file opening arguments and the complete output."""
        with patch('requests.Session.get') as get, patch('builtins.open', mock_open()) as output:
            get.return_value.content = html.encode('utf-8')
            scrape(**options)
            writes = output.return_value.write.call_args_list
            return output.call_args, ''.join(call.args[0] for call in writes)

    def test_json(self):
        """Keep dates, missing fields and accented text in the JSON snapshot."""
        opened, text = self.save(SCHEDULE, as_json=True)
        self.assertEqual(opened.args, ('SkiEvents.json', 'w'))
        self.assertEqual(opened.kwargs['encoding'], 'utf-8')
        self.assertIn('Wisła', text)
        self.assertEqual(json.loads(text), [
            {'date': 'Saturday', 'time': '12:00', 'competition': 'Wisła', 'event': 'Qualifying'},
            {'date': 'Saturday', 'time': '16:00', 'competition': None, 'event': None},
            {'date': 'Sunday', 'time': '13:00', 'competition': None, 'event': None},
        ])

    def test_empty_schedule(self):
        """Produce a valid JSON array even when there are no events."""
        _, text = self.save('<html></html>', as_json=True)
        self.assertEqual(json.loads(text), [])

    def test_default_text(self):
        """Append to the original text file by default."""
        opened, text = self.save('<div class="programgl_data">Saturday</div>')
        self.assertEqual(opened.args, ('SkiEvents.txt', 'a+'))
        self.assertEqual(text, 'Saturday \n')
