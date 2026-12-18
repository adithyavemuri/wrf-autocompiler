"""Run actual WPS configuration logic against an offline generated-file fixture."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

SCRIPT=(Path(__file__).resolve().parents[1]/"build_wrf.sh").read_text()
FUNCTION=re.search(r"(?ms)^configure_wps\(\) \{\n.*?^\}",SCRIPT)[0]


class WpsOpenmp(unittest.TestCase):
    def test_serial_wps_links_only_the_active_wrf_openmp_flags(self):
        for flags,expected in (("-fopenmp",True),("# -fopenmp",False)):
            with self.subTest(flags=flags),tempfile.TemporaryDirectory() as name:
                root=Path(name)
                (root/"wrf").mkdir();(root/"wps").mkdir()
                (root/"wrf/configure.wrf").write_text(f"OMP = {flags}\n")
                configure=root/"wps/configure"
                configure.write_text("#!/bin/sh\nread choice\nprintf 'SFC = gfortran\\nLDFLAGS =\\n' > configure.wps\n")
                configure.chmod(0o755)
                code=f'''set -euo pipefail
{FUNCTION}
WRF_SOURCE_DIR="$PWD/wrf"
WPS_SOURCE_DIR="$PWD/wps"
DEPENDENCY_MODE=system
NETCDF_PREFIX=fixture
COMPILER_FAMILY=gnu
FC=gfortran
WPS_CONFIGURE_OPTION=1
resolve_wps_option() {{ :; }}
log() {{ :; }}
configure_wps
'''
                result=subprocess.run(["bash","-c",code],cwd=root,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual("-fopenmp" in (root/"wps/configure.wps").read_text(),expected)


if __name__=="__main__":
    unittest.main()
