"""Offline regressions for the Block F archive verifier."""

import json
from pathlib import Path
import subprocess
from unittest import TestCase
from unittest.mock import patch

from scripts import verify_block_f_archive as archive

HEADER = "path,artifact_type,public_safe,size_bytes,sha256\n"
ROW = f"index.html,PAGE,true,4,{archive.sha(b'html')}\n"
INDEX = (HEADER + ROW).encode()
MANIFEST = {
    "release": archive.ORIGINAL, "state": "DELIVERED",
    "artifact_index_sha256": archive.sha(INDEX), "public_artifact_count": 1,
}


class ArchiveVerifierTest(TestCase):
    def test_only_exactly_scoped_archive_index_rows_are_accepted(self):
        self.assertEqual(archive.inventory(INDEX), {"index.html": (4, archive.sha(b"html"))})
        for text in (HEADER, HEADER + ROW + ROW, HEADER + ROW.replace("true", "false"),
                     HEADER + ROW.replace("index.html", "../index.html")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                archive.inventory(text.encode())

    def test_exact_archive_can_pass_even_when_current_branch_differs(self):
        current = "current-commit"
        def resolve(root, ref):
            return current if ref == "HEAD" else archive.PIN

        def read(root, commit, path):
            return {
                archive.MANIFEST: json.dumps(MANIFEST).encode(),
                archive.INDEX: INDEX, "index.html": b"html" if commit == archive.PIN else b"different",
            }[path]

        with patch.object(archive, "resolve", resolve), patch.object(archive, "read_blob", read):
            self.assertEqual(archive.audit(Path("."))["status"], "PASS")
            both = archive.audit(Path("."), "HEAD")
        self.assertEqual(both["status"], "PASS")
        self.assertEqual(both["comparison"]["relationship"], "DIFFERS_FROM_ARCHIVE")
        self.assertTrue(both["historical_release"]["matches_archive"])
        self.assertEqual(both["comparison"]["different"], ["index.html"])

    def test_missing_comparison_artifact_and_wrong_release_tag(self):
        with patch.object(archive, "read_blob", side_effect=subprocess.CalledProcessError(128, "git")):
            result = archive.verify_entries(Path("."), "arbitrary", archive.inventory(INDEX))
        self.assertEqual(result["missing"], ["index.html"])
        self.assertFalse(result["matches_archive"])
        with patch.object(archive, "resolve", return_value="unexpected"), self.assertRaisesRegex(ValueError, "pinned commit"):
            archive.audit(Path("."))

    def test_missing_or_inconsistent_index_evidence_blocks_archive(self):
        with patch.object(archive, "resolve", return_value=archive.PIN):
            for changed in (
                {**MANIFEST, "artifact_index_sha256": "wrong"},
                {**MANIFEST, "public_artifact_count": 2},
                {**MANIFEST, "state": "PENDING"},
            ):
                with self.subTest(changed=changed), patch.object(
                    archive, "read_blob", side_effect=[json.dumps(changed).encode(), INDEX]
                ), self.assertRaises(ValueError):
                    archive.audit(Path("."))
