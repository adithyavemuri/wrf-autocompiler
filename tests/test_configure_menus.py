"""Offline regressions for the actual Bash functions; no compiler/downloads."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / "build_wrf.sh").read_text()
FUNCTIONS = "\n".join(re.search(r"(?ms)^" + name + r"\(\) \{\n.*?^\}", SCRIPT)[0]
                      for name in ("compiler_menu_pattern", "menu_option_from_file",
                                   "resolve_wrf_option", "resolve_wps_option", "show_configure_help"))
WRF_MENU = """
 13. (serial)  14. (smpar)  15. (dmpar)  16. (dm+sm)   INTEL (ifort/icc)
 32. (serial)  33. (smpar)  34. (dmpar)  35. (dm+sm)   GNU (gfortran/gcc)
 65. (serial)  66. (smpar)  67. (dmpar)  68. (dm+sm)   Intel (ifx/icx)
"""
WPS_MENU = """
  1. Linux x86_64, gfortran    (serial)
  2. Linux x86_64, gfortran    (dmpar)
  3. Linux x86_64, Intel      (serial)
"""


class Menus(unittest.TestCase):
    def run_bash(self, code, directory=None):
        return subprocess.run(["bash", "-c", "set -Eeuo pipefail\n" + FUNCTIONS + "\n" + code],
                              cwd=directory, capture_output=True, text=True, timeout=5)

    def test_explicit_choices_succeed_under_errexit(self):
        for name, variable in (("resolve_wrf_option", "WRF_CONFIGURE_OPTION"),
                               ("resolve_wps_option", "WPS_CONFIGURE_OPTION")):
            with self.subTest(name=name):
                result = self.run_bash(f'{variable}=34\n{name}\necho continued')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "continued")

    def test_wrf_number_matches_mode_not_first_number_on_row(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "menu").write_text(WRF_MENU)
            for mode, option in (("serial", 32), ("smpar", 33), ("dmpar", 34), ("dm+sm", 35)):
                with self.subTest(mode=mode):
                    result = self.run_bash(f'menu_option_from_file menu "gnu|gfortran" "{mode}"', directory)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), str(option))

    def test_wps_compiler_before_parallel_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "menu").write_text(WPS_MENU)
            for family, mode, option in (("gnu|gfortran", "serial", 1), ("gnu|gfortran", "dmpar", 2), ("intel", "serial", 3)):
                with self.subTest(family=family, mode=mode):
                    result = self.run_bash(f'menu_option_from_file menu "{family}" "{mode}"', directory)
                    self.assertEqual(result.stdout.strip(), str(option))

    def test_auto_and_help_send_upstreams_explicit_quit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for folder, menu in (("wrf", WRF_MENU), ("wps", WPS_MENU)):
                (root / folder).mkdir()
                configure = root / folder / "configure"
                configure.write_text("#!/bin/sh\ncat <<'MENU'\n" + menu + "MENU\nread -r choice\n"
                                     '[ "$choice" = -1 ] || exit 23\necho quit >> ../quit-count\nexit 1\n')
                configure.chmod(0o755)
            code = '''LOG_DIR="$PWD"
WRF_SOURCE_DIR="$PWD/wrf"
WPS_SOURCE_DIR="$PWD/wps"
COMPILER_FAMILY=gnu
PARALLELISM=dmpar
WRF_CONFIGURE_OPTION=auto
WPS_CONFIGURE_OPTION=auto
resolve_wrf_option
resolve_wps_option
printf "selected %s %s\\n" "$WRF_CONFIGURE_OPTION" "$WPS_CONFIGURE_OPTION"
log() { :; }
show_configure_help
'''
            result = self.run_bash(code, directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("selected 34 1", result.stdout)
            self.assertEqual((root / "quit-count").read_text().splitlines(), ["quit"] * 4)


if __name__ == "__main__":
    unittest.main()
