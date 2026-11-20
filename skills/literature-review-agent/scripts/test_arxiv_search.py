#!/usr/bin/env python3
"""
test_arxiv_search.py — Unit tests for arXiv search helper.
Runs stdlib-only via unittest.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arxiv_search import build_arxiv_url, parse_arxiv_response


SAMPLE_ATOM_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.05123v1</id>
    <published>2024-01-10T14:20:00Z</published>
    <title>
      RIS-Assisted Near-Field Beamforming for 6G
      Sub-THz Networks
    </title>
    <summary>
      In this paper, we propose an energy-efficient beamforming algorithm
      for reconfigurable intelligent surface (RIS) aided 6G communications.
    </summary>
    <author>
      <name>Alice Johnson</name>
    </author>
    <author>
      <name>Bob Smith</name>
    </author>
    <arxiv:primary_category term="eess.SP" scheme="http://arxiv.org/schemas/atom"/>
  </entry>
</feed>
"""


class TestArxivSearch(unittest.TestCase):

    def test_build_arxiv_url_basic(self):
        url = build_arxiv_url("6G RIS beamforming", num_results=5)
        self.assertIn("search_query=all:6G+AND+all:RIS+AND+all:beamforming", url)
        self.assertIn("max_results=5", url)

    def test_build_arxiv_url_with_category(self):
        url = build_arxiv_url("beamforming", num_results=10, category="eess.SP")
        self.assertIn("cat:eess.SP", url)

    def test_parse_arxiv_response(self):
        candidates = parse_arxiv_response(SAMPLE_ATOM_XML, discovered_for=["related_work[1]"])
        self.assertEqual(len(candidates), 1)
        c = candidates[0]
        self.assertEqual(c["title"], "RIS-Assisted Near-Field Beamforming for 6G Sub-THz Networks")
        self.assertEqual(c["arxiv_id"], "2401.05123")
        self.assertEqual(c["year"], 2024)
        self.assertEqual(c["authors"], ["Alice Johnson", "Bob Smith"])
        self.assertIn("reconfigurable intelligent surface", c["snippet"])
        self.assertEqual(c["discovered_for"], ["related_work[1]"])

    def test_parse_malformed_xml(self):
        candidates = parse_arxiv_response("<not-valid-xml")
        self.assertEqual(candidates, [])


if __name__ == "__main__":
    unittest.main()
