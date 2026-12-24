#!/usr/bin/env python3

"""Offline integration tests for the canonical CLI and compatibility wrappers."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def _write(root, relative_path, content):
    path = os.path.join(root, relative_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="UTF-8", newline="\n") as f:
        f.write(content)


def _source_metadata(name, url):
    return json.dumps(
        {
            "name": name,
            "description": name + " description",
            "homeurl": url,
            "frequency": "frequently",
            "issues": url + "/issues",
            "url": url + "/hosts",
            "license": "MIT",
        }
    )


class TestRepositoryEntryPointHelp(unittest.TestCase):
    def _run(self, args):
        return subprocess.run(
            [sys.executable] + args,
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def test_update_wrapper_help(self):
        result = self._run(
            [os.path.join("script", "updateBlackholeFile.py"), "--help"]
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--extensions", result.stdout)
        self.assertIn("--skipstaticblackhole", result.stdout)

    def test_cli_generate_help(self):
        result = self._run(["-m", "src.cli", "generate", "--help"])

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--extensions", result.stdout)
        self.assertIn("--minimise", result.stdout)

    def test_cli_without_command_prints_help_and_fails(self):
        result = self._run(["-m", "src.cli"])

        self.assertEqual(result.returncode, 1)
        self.assertIn("usage:", result.stdout)


class TestTempRepositoryEntryPoints(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self._copy_runtime_files()
        self._write_fixture_tree()

    def tearDown(self):
        shutil.rmtree(self.root)

    def _copy_runtime_files(self):
        os.makedirs(os.path.join(self.root, "script"))
        os.makedirs(os.path.join(self.root, "src"))

        for script_name in ("updateBlackholeFile.py", "updateReadme.py"):
            shutil.copy2(
                os.path.join(REPO_ROOT, "script", script_name),
                os.path.join(self.root, "script", script_name),
            )

        src_dir = os.path.join(REPO_ROOT, "src")
        for filename in os.listdir(src_dir):
            if filename.endswith(".py"):
                shutil.copy2(
                    os.path.join(src_dir, filename),
                    os.path.join(self.root, "src", filename),
                )

    def _write_fixture_tree(self):
        _write(self.root, "blackhole", "")
        _write(self.root, "data/one/update.json", _source_metadata("One", "https://one.example"))
        _write(self.root, "data/one/blackhole", "0.0.0.0 base.example.com\n")
        _write(
            self.root,
            "extensions/social/update.json",
            _source_metadata("Social", "https://social.example"),
        )
        _write(
            self.root,
            "extensions/social/blackhole",
            "0.0.0.0 social.example.com\n",
        )
        _write(
            self.root,
            "readme_template.md",
            "# @GEN_DATE@\n@EXTENSIONS@\n@EXTENSIONS_HEADER@\n"
            "@NUM_ENTRIES@\n@SUBFOLDER@\n@TOCROWS@\n@SOURCEROWS@\n"
            "@SIZEHISTORY@\n",
        )
        _write(
            self.root,
            "readmeData.json",
            json.dumps(
                {
                    "base": {
                        "location": "",
                        "no_unified_blackhole": False,
                        "entries": 7,
                        "sourcesdata": [],
                    }
                }
            ),
        )

    def _run_temp(self, args):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        return subprocess.run(
            [sys.executable] + args,
            cwd=self.root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def test_cli_generate_offline_against_temp_repo(self):
        result = self._run_temp(
            [
                "-m",
                "src.cli",
                "generate",
                "--auto",
                "--noupdate",
                "--skipstaticblackhole",
                "--nogendata",
                "--output",
                "out",
                "--extensions",
                "social",
            ]
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        with open(
            os.path.join(self.root, "out", "blackhole"),
            "r",
            encoding="UTF-8",
        ) as f:
            contents = f.read()
        self.assertIn("0.0.0.0 base.example.com", contents)
        self.assertIn("0.0.0.0 social.example.com", contents)
        self.assertIn("# Extensions added to this file: social", contents)

    def test_update_wrapper_generates_offline_in_temp_repo(self):
        result = self._run_temp(
            [
                os.path.join("script", "updateBlackholeFile.py"),
                "--auto",
                "--noupdate",
                "--skipstaticblackhole",
                "--nogendata",
                "--output",
                "wrapper-out",
                "--extensions",
                "social",
            ]
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        with open(
            os.path.join(self.root, "wrapper-out", "blackhole"),
            "r",
            encoding="UTF-8",
        ) as f:
            contents = f.read()
        self.assertIn("0.0.0.0 base.example.com", contents)
        self.assertIn("0.0.0.0 social.example.com", contents)

    def test_readme_wrapper_generates_readme_in_temp_repo(self):
        result = self._run_temp(
            [os.path.join("script", "updateReadme.py")]
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        with open(
            os.path.join(self.root, "readme.md"),
            "r",
            encoding="UTF-8",
        ) as f:
            contents = f.read()
        self.assertIn("\n7\n", contents)
        self.assertNotIn("@GEN_DATE@", contents)
        self.assertNotIn("@NUM_ENTRIES@", contents)
        self.assertIn("Unified blackhole = **(adware + malware)**", contents)
        self.assertIn("blackhole_file_size_history.png", contents)


if __name__ == "__main__":
    unittest.main()
