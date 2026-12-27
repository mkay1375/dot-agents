import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "measure_storage.py"


@unittest.skipUnless(os.name == "posix", "Requires POSIX file allocation statistics")
class StorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "Scan here"
        self.root.mkdir()

    def scan(self, *args, expected=0):
        result = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        if not expected:
            return json.loads(result.stdout)

    def test_allocated_bytes_hard_links_and_ranking(self):
        file = self.root / ".sparse"
        with file.open("wb") as stream:
            stream.seek(1024 * 1024)
            stream.write(b"x")
        os.link(file, self.root / "duplicate")
        directory = self.root / "large"
        directory.mkdir()
        payload = directory / "data"
        payload.write_bytes(os.urandom(128 * 1024))
        result = self.scan(self.root)
        self.assertEqual(result["read_errors"], 0)
        blocks = sum(path.stat().st_blocks for path in (file, directory, payload))
        self.assertEqual(sum(row["bytes"] for row in result["children"]), blocks * 512)
        top = self.scan(self.root, "--top", "1")
        self.assertEqual(top["children"], result["children"][:1])
        self.assertEqual(top["children"][0]["bytes"],
                         max(row["bytes"] for row in result["children"]))

    def test_does_not_follow_links_or_accept_linked_ancestors(self):
        link = self.root / "cycle"
        link.symlink_to(self.root.parent)
        self.assertEqual(self.scan(self.root)["skipped_links_or_mounts"], 1)
        self.scan(link / self.root.name, expected=2)
        self.scan(self.root, "--top", "0", expected=2)
