"""The public architecture status must not outpace its QA evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build_page07_public_data as page


class ArchitectureEvidence(unittest.TestCase):
    def test_each_required_gate_needs_explicit_pass(self):
        published = json.loads(page.QA_PATH.read_text(encoding="utf-8"))
        required = published["gates"]
        self.assertEqual(len(required), 9)
        with tempfile.TemporaryDirectory() as tmp, patch.object(page, "QA_PATH", Path(tmp) / "qa.json"):
            self.assertEqual(page.qa_state()[0], "IN_PROGRESS")
            for keys in [[], *[[k for k in required if k != missing] for missing in required]]:
                with self.subTest(keys=keys):
                    page.QA_PATH.write_text(json.dumps({"status": "PASS", "gates": dict.fromkeys(keys, "PASS")}))
                    status, gates = page.qa_state()
                    self.assertEqual(status, "IN_PROGRESS")
                    self.assertTrue(all(gates[k] == "PENDING" for k in required if k not in keys))
            page.QA_PATH.write_text(json.dumps({"status": "PASS", "gates": dict.fromkeys(required, "PASS")}))
            self.assertEqual(page.qa_state()[0], "DELIVERED")
