import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build

NOW = 1798612800  # 2026-12-30T06:40:00Z

def listing(**changes):
    fields = dict(source='Indeed', url='https://in.indeed.com/viewjob?jk=ba8c16fe54719009&from=tracking',
                  title='Electrical Engineer Intern', company='Example', location='Pune, India', internship=True,
                  found='2026-12-29T12:00:00+05:30', expires='2027-01-01T00:00:00+05:30')
    return {**fields, **changes}

class PortalTests(unittest.TestCase):
    def read_rows(self, *items):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp, 'openings.json')
            fixture.write_text(json.dumps(items), encoding='utf-8')
            with patch('build.Path', return_value=fixture):
                return build.portals(now=NOW)

    def test_only_specific_allowed_pages(self):
        self.assertEqual(len(self.read_rows(listing(), listing(source='Naukri'),
                        listing(url='https://in.indeed.com.evil.test/viewjob?jk=ba8c16fe54719009'),
                        listing(url='https://in.indeed.com/jobs?q=engineering'))), 1)

    def test_dates_and_deduplication(self):
        active = listing(posted='2026-12-29T10:00:00+05:30')
        rows = self.read_rows(active, listing(found='2026-12-30T10:00:00+05:30'),
                              listing(url='https://wellfound.com/jobs/111-embedded-engineer',
                                      source='Wellfound', expires='2026-12-29T22:00:00+05:30'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][2], 'https://in.indeed.com/viewjob?jk=ba8c16fe54719009')
        self.assertLess(rows[0][9], rows[0][6])
        self.assertIn('Electrical & EEE', rows[0][3])

    def test_glassdoor_original_url_keeps_listing_id(self):
        row, = self.read_rows(listing(source='Glassdoor', url='https://www.glassdoor.co.in/job-listing/intern.htm?jl=1234567890&ref=tracker'))
        self.assertEqual(row[2], 'https://www.glassdoor.co.in/job-listing/intern.htm?jl=1234567890')
        self.assertEqual(row[9], 0)
