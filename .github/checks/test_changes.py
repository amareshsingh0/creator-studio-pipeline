import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_changes as policy


def release():
    return {
        "repository": {"id": 1, "owner": {"login": "owner"}},
        "sender": {"login": "owner"},
        "pull_request": {
            "user": {"login": "owner"},
            "head": {"ref": "development", "repo": {"id": 1}, "sha": "a" * 40},
            "base": {"ref": "main", "sha": "b" * 40},
            "body": "Manually verified " + "a" * 40,
        },
    }


class BranchTests(unittest.TestCase):
    def test_release_is_bound_to_the_tested_revision(self):
        event = release()
        self.assertEqual(policy.ci_base(event), "b" * 40)
        event["pull_request"]["head"]["sha"] = "c" * 40
        with self.assertRaises(ValueError):
            policy.ci_base(event)

    def test_no_direct_task_or_fork_release(self):
        for head in ({"ref": "fix/header"}, {"repo": {"id": 2}}):
            event = release()
            event["pull_request"]["head"].update(head)
            with self.assertRaises(ValueError):
                policy.ci_base(event)

    def test_missing_owner_confirmation(self):
        event = release()
        event["pull_request"]["body"] = None
        with self.assertRaises(ValueError):
            policy.ci_base(event)
        event = release()
        event["sender"]["login"] = "guest"
        with self.assertRaises(ValueError):
            policy.ci_base(event)

    def test_task_targets_development(self):
        event = release()
        pr = event["pull_request"]
        pr["base"]["ref"] = "development"
        pr["head"]["ref"] = "fix/header"
        pr["body"] = None
        self.assertEqual(policy.ci_base(event), pr["base"]["sha"])
        pr["head"]["ref"] = "main"
        with self.assertRaises(ValueError):
            policy.ci_base(event)

    @patch.object(policy, "git", return_value=b"base\n")
    def test_later_push_still_checks_the_entire_task(self, git):
        policy.ci_base({"ref": "refs/heads/fix/header", "before": "last-push"})
        git.assert_called_once_with("merge-base", "HEAD", "origin/development")
        policy.ci_base({"ref": "refs/heads/development"})
        git.assert_called_with("merge-base", "HEAD", "origin/main")
        self.assertEqual(policy.ci_base({"ref": "refs/heads/main", "before": "old"}), "old")


class SizeTests(unittest.TestCase):
    def test_physical_lines_include_blanks_and_unterminated_last_line(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            source = Path(folder) / "two words.ts"
            source.write_bytes(b"// comment\r\n" + b"\r\n" * 298 + b"code")
            self.assertEqual(policy.check([source]), 0)
            source.write_bytes(source.read_bytes() + b"\r\nextra")
            self.assertEqual(policy.check([source]), 1)
            document = source.rename(source.with_suffix(".md"))
            self.assertEqual(policy.check([document]), 0)
