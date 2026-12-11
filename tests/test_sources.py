"""Exercise the actual Bash source-selection functions against local Git fixtures."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / "build_wrf.sh").read_text()
FUNCTIONS = "\n".join(re.search(r"(?ms)^" + name + r"\(\) \{\n.*?^\}", SCRIPT)[0]
                      for name in ("clone_recursive", "validate_wrf_selection", "prepare_wrf_source", "build_wrf", "build_wps"))


class Sources(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "local repository"
        self.repo.mkdir()
        self.env = dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_AUTHOR_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_NAME="Fixture",
                        GIT_COMMITTER_EMAIL="fixture@example.invalid")
        self.git("init", "-q", "-b", "main")
        (self.repo / "source.F").write_text("! synthetic source, never compiled\n")
        self.git("add", ".")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "first")
        self.first = self.git("rev-parse", "HEAD")
        self.git("tag", "v4.7.1")
        (self.repo / "source.F").write_text("! second synthetic revision\n")
        self.git("add", ".")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "second")
        self.second = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], env=self.env,
                              check=True, capture_output=True, text=True).stdout.strip()

    def run_bash(self, code, repository=None, ref="v4.7.1", explicit=1):
        setup = f'''ROOT_DIR="$PWD/build"
WRF_SOURCE_DIR="$ROOT_DIR/sources/WRF-4.7.1-recursive"
WRF_REPOSITORY={shlex.quote(str(repository or self.repo))}
WRF_REF={shlex.quote(ref)}
WRF_SOURCE_EXPLICIT={explicit}
log() {{ :; }}
'''
        return subprocess.run(["bash", "-c", "set -Eeuo pipefail\n" + FUNCTIONS + "\n" + setup + code],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=15)

    def test_tag_branch_and_full_commit(self):
        for ref, expected in [("v4.7.1", self.first), ("main", self.second), (self.first, self.first)]:
            with self.subTest(ref=ref):
                result = self.run_bash('ROOT_DIR="$PWD/'+ref+'"\nWRF_SOURCE_DIR="$ROOT_DIR/source"\n'
                                       'prepare_wrf_source\nprintf "%s" "$WRF_SOURCE_COMMIT"', ref=ref)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.endswith(expected), result.stdout)

    def test_reuse_same_selection(self):
        result = self.run_bash('prepare_wrf_source\nprepare_wrf_source\necho reused')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("reused", result.stdout)

    def test_changed_commit_is_not_checked_out_or_reused(self):
        result = self.run_bash('prepare_wrf_source\nWRF_REF=main\nprepare_wrf_source')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("new WRF_BUILD_ROOT", result.stderr)
        head = subprocess.check_output(["git", "-C", str(self.root / "build/sources/WRF-4.7.1-recursive"), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(head, self.first)

    def test_changed_repository_is_rejected(self):
        other = self.root / "other"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(other)], env=self.env, check=True)
        result = self.run_bash('prepare_wrf_source\nWRF_REPOSITORY="$PWD/other"\nprepare_wrf_source')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("new WRF_BUILD_ROOT", result.stderr)

    def test_unavailable_commit_fails(self):
        result = self.run_bash('prepare_wrf_source', ref="0" * 40)
        self.assertNotEqual(result.returncode, 0)

    def test_pinned_submodule_is_initialized(self):
        module = self.root / "module"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(module)], env=self.env, check=True)
        self.git("submodule", "add", "-q", str(module), "module")
        self.git("-c", "commit.gpgsign=false", "commit", "-qam", "add fixture submodule")
        result = self.run_bash('prepare_wrf_source\ntest -f "$WRF_SOURCE_DIR/module/source.F"',
                               ref=self.git("rev-parse", "HEAD"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_inputs(self):
        for repository, ref in [("ext::command", "main"), ("https://name:secret@example.invalid/repo", "main"),
                                (str(self.repo), "--help"), (str(self.repo), "bad..ref")]:
            with self.subTest(repository=repository, ref=ref):
                result = self.run_bash('validate_wrf_selection', repository=repository, ref=ref)
                self.assertNotEqual(result.returncode, 0)

    def test_forge_prestaged_selection_is_preserved(self):
        build = self.root / "build"
        build.mkdir()
        (build / "wrf-source.json").write_text(json.dumps({"source": {"repository": str(self.repo), "commit": self.first}}))
        result = self.run_bash('prepare_wrf_source\necho "$WRF_SOURCE_COMMIT"', explicit=0,
                               repository="https://github.com/wrf-model/WRF.git")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.rstrip().endswith(self.first))

    def test_invalid_forge_record_does_not_fall_back_to_upstream(self):
        build = self.root / "build"
        build.mkdir()
        (build / "wrf-source.json").write_text('{"source": {"repository": "bad"}}')
        result = self.run_bash('prepare_wrf_source', explicit=0)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((build / "sources").exists())

    def test_source_is_part_of_wrf_and_wps_reuse_fingerprints(self):
        for name, executables in [("build_wrf", ["main/wrf.exe"]), ("build_wps", ["geogrid.exe", "ungrib.exe", "metgrid.exe"])]:
            code = '''WPS_SOURCE_DIR="$WRF_SOURCE_DIR"
COMPILER_FAMILY=gnu; CC=true; FC=true; DEPENDENCY_MODE=local
NETCDF_PREFIX=/synthetic; PARALLELISM=dmpar; WRF_TARGET=em_real
WRF_NESTING_OPTION=1; WRF_CONFIGURE_OPTION=34; WPS_CONFIGURE_OPTION=1
WRF_SOURCE_COMMIT=first; RECONFIGURE=0
mkdir -p "$WRF_SOURCE_DIR/main"
'''
            for path in executables:
                code += f'touch "$WRF_SOURCE_DIR/{path}"\nchmod +x "$WRF_SOURCE_DIR/{path}"\n'
            # A matching configuration must reuse; changing only the commit must fail.
            function = re.search(r"(?ms)^" + name + r"\(\) \{\n.*?^\}", SCRIPT)[0]
            signature = re.search(r'local signature="(.*)"', function)[1]
            code += f'printf "%s\\n" "{signature}" > "$WRF_SOURCE_DIR/.wrf-autocompiler-config"\n'
            code += name + '\nWRF_SOURCE_COMMIT=second\n' + name
            result = self.run_bash(code)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("configuration fingerprint", result.stderr)

    def test_help_keeps_official_default_and_exposes_overrides(self):
        path = Path(__file__).resolve().parents[1] / "build_wrf.sh"
        result = subprocess.run(["bash", str(path), "--help"], capture_output=True, text=True, check=True)
        self.assertIn("--wrf-repository", result.stdout)
        self.assertIn("--wrf-ref", result.stdout)
        self.assertIn('WRF_REPOSITORY="${WRF_REPOSITORY:-https://github.com/wrf-model/WRF.git}"', SCRIPT)


if __name__ == "__main__":
    unittest.main()
