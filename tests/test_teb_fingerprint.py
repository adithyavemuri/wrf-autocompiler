"""Exercise the actual Bash reuse fingerprint with inert executable fixtures."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

SCRIPT=(Path(__file__).resolve().parents[1]/"build_wrf.sh").read_text()
FUNCTION=re.search(r"(?ms)^build_wrf\(\) \{\n.*?^\}",SCRIPT)[0]


class TebFingerprint(unittest.TestCase):
    def test_library_change_or_teb_disable_cannot_reuse_old_executables(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            (root/"wrf/main").mkdir(parents=True)
            (root/"teb").mkdir()
            (root/"teb/libteb.so").write_bytes(b"SYNTHETIC library, never loaded")
            compile_script=root/"wrf/compile"
            compile_script.write_text("#!/bin/bash\nfor name in wrf real ndown tc; do touch main/$name.exe; chmod +x main/$name.exe; done\n")
            compile_script.chmod(0o755)
            code=f'''set -euo pipefail
{FUNCTION}
WRF_SOURCE_DIR="$PWD/wrf"
LOG_DIR="$PWD"
COMPILER_FAMILY=gnu
CC=cc
FC=gfortran
DEPENDENCY_MODE=system
NETCDF_PREFIX=fixture
PARALLELISM=dmpar
WRF_TARGET=em_real
WRF_NESTING_OPTION=1
WRF_CONFIGURE_OPTION=auto
WRF_REPOSITORY=fixture
WRF_SOURCE_COMMIT=fixture
RECONFIGURE=0
JOBS=1
WRF_TEB=1
TEB_PATH="$PWD/teb"
log() {{ :; }}
configure_wrf() {{ :; }}
build_wrf
build_wrf
'''
            first=subprocess.run(["bash","-c",code],cwd=root,capture_output=True,text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            marker=root/"wrf/.wrf-autocompiler-config"
            self.assertIn("teb_sha256=",marker.read_text())
            (root/"teb/libteb.so").write_bytes(b"CHANGED fixture")
            changed=subprocess.run(["bash","-c",code],cwd=root,capture_output=True,text=True)
            self.assertNotEqual(changed.returncode,0)
            self.assertIn("fingerprint",changed.stderr)
            disabled=subprocess.run(["bash","-c",code.replace("WRF_TEB=1","WRF_TEB=0")],
                cwd=root,capture_output=True,text=True)
            self.assertNotEqual(disabled.returncode,0)
            self.assertIn("fingerprint",disabled.stderr)


if __name__=="__main__":
    unittest.main()
