"""Rootless source shebang adaptation; no downloads or system-file edits."""
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / "build_wrf.sh").read_text()
FUNCTION = re.search(r"(?ms)^download_sources\(\) \{\n.*?^\}", SCRIPT)[0]


class ExistingCsh(unittest.TestCase):
    @unittest.skipIf(Path("/bin/csh").exists(), "Absolute system C shell needs no adaptation")
    def test_existing_path_interpreter_without_new_root_bootstrap(self):
        for shell in ("tcsh", "csh"):
            with self.subTest(shell=shell), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                interpreter = root / shell
                interpreter.write_text("#!/bin/sh\nprintf 'fixture interpreter invoked\\n'\n")
                interpreter.chmod(0o755)
                for tree in ("wrf", "wps"):
                    (root / tree).mkdir()
                    script = root / tree / "compile"
                    script.write_text("#!/bin/csh -f\n# fixture only\n")
                    script.chmod(0o755)
                    (root / tree / "unchanged").write_text("#!/bin/sh\n# unchanged\n")
                code = f'''set -Eeuo pipefail
{FUNCTION}
DEPENDENCY_MODE=system
BUILD_WPS=yes
CONFIGURE_HELP=0
WRF_SOURCE_DIR="$PWD/wrf"
WPS_SOURCE_DIR="$PWD/wps"
WPS_VERSION=4.6.0
AUX_DIR="$PWD/empty-build-tools"
prepare_wrf_source() {{ :; }}
clone_recursive() {{ :; }}
command() {{
  if [[ "$1" == -v && "$2" == {shell} ]]; then
    printf '%s\\n' {shlex.quote(str(interpreter))}
  elif [[ "$1" == -v ]]; then
    return 1
  else
    builtin command "$@"
  fi
}}
download_sources
./wrf/compile
./wps/compile
'''
                result = subprocess.run(["bash", "-c", code], cwd=root,
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count("fixture interpreter invoked"), 2)
                for tree in ("wrf", "wps"):
                    self.assertEqual((root / tree / "compile").read_text().splitlines()[0], f"#!{interpreter} -f")
                    self.assertEqual((root / tree / "unchanged").read_text(), "#!/bin/sh\n# unchanged\n")


if __name__ == "__main__":
    unittest.main()
