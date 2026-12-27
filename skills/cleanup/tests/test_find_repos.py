import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "find_repos.py"


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.projects = self.root / "Project roots"
        self.projects.mkdir()
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                        *args], env=self.env, cwd=self.root, check=True, capture_output=True)

    def scan(self, *roots, expected=0):
        result = subprocess.run([sys.executable, SCRIPT, *roots], env=self.env, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return json.loads(result.stdout)

    def test_groups_linked_worktrees_but_keeps_independent_clones(self):
        repo = self.root / "outside"
        self.git("init", "-b", "main", repo)
        self.git("-C", repo, "commit", "--allow-empty", "-m", "fixture")
        first = self.projects / "nested" / "first"
        second = self.projects / "second"
        clone = self.projects / "clone"
        self.git("-C", repo, "worktree", "add", "--detach", first)
        self.git("-C", repo, "worktree", "add", "--detach", second)
        self.git("clone", repo, clone)
        result = self.scan(self.projects, first)
        self.assertEqual(result["issues"], [])
        self.assertEqual({r["common_dir"]: r["checkouts"] for r in result["repositories"]}, {
            str(repo / ".git"): [str(first), str(second)],
            str(clone / ".git"): [str(clone)],
        })

    def test_submodule_is_not_an_independent_project(self):
        repo = self.root / "library"
        self.git("init", "-b", "main", repo)
        self.git("-C", repo, "commit", "--allow-empty", "-m", "fixture")
        self.git("init", self.projects)
        self.git("-C", self.projects, "-c", "protocol.file.allow=always",
                 "submodule", "add", repo, "library")
        result = self.scan(self.projects, expected=1)
        self.assertEqual(len(result["issues"]), 1)
        self.assertEqual([r["checkouts"] for r in result["repositories"]], [[str(self.projects)]])

    def test_broken_markers_do_not_hide_valid_repos(self):
        repo = self.projects / "good"
        self.git("init", repo)
        self.git("init", self.projects / "node_modules" / "dependency")
        (self.projects / ".git").write_text("gitdir: nowhere\n")
        result = self.scan(self.projects, self.root / "missing", expected=1)
        self.assertEqual(len(result["issues"]), 2)
        self.assertEqual([r["checkouts"] for r in result["repositories"]], [[str(repo)]])

    @unittest.skipIf(os.name == "nt", "Windows symlink creation can require elevation")
    def test_links_are_not_project_roots(self):
        outside = self.root / "outside"
        self.git("init", outside)
        link = self.projects / "link"
        link.symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.scan(self.projects)["repositories"], [])
        self.assertEqual(self.scan(link, expected=1)["repositories"], [])
