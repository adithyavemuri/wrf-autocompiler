"""A reused user-local MPI/netCDF toolchain must work from a clean shell."""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

SCRIPT=(Path(__file__).resolve().parents[1]/"build_wrf.sh").read_text()
FUNCTION=re.search(r"(?ms)^write_environment_file\(\) \{\n.*?^\}",SCRIPT)[0]


class Activation(unittest.TestCase):
    def test_existing_dependencies_and_teb_survive_a_clean_environment(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            for path in ('mpi/bin','mpi/lib','netcdf/bin','netcdf/lib','teb'):
                (root/path).mkdir(parents=True,exist_ok=True)
            launcher=root/'mpi/bin/mpiexec'
            launcher.write_text('#!/bin/sh\nexit 0\n');launcher.chmod(0o755)
            code=f'''set -euo pipefail
{FUNCTION}
ROOT_DIR="$PWD"
AUX_DIR="$PWD/build-tools"
INSTALL_DIR="$PWD/unused"
WRF_SOURCE_DIR="$PWD/wrf"
NETCDF_PREFIX="$PWD/netcdf"
DEPENDENCY_MODE=system
PARALLELISM=dm+sm
WRF_TEB=1
TEB_PATH="$PWD/teb"
write_environment_file
'''
            env=dict(os.environ,PATH=str(launcher.parent)+':/usr/bin:/bin')
            result=subprocess.run(['bash','-c',code],cwd=root,env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            fresh=subprocess.run(['bash','--noprofile','--norc','-c',
                'source "$1"; command -v mpiexec; printf "%s" "$LD_LIBRARY_PATH"',
                'activation-test',str(root/'activate.sh')],env={'PATH':'/usr/bin:/bin'},capture_output=True,text=True)
            self.assertEqual(fresh.returncode,0,fresh.stderr)
            self.assertIn(str(launcher),fresh.stdout)
            self.assertIn(str(root/'teb'),fresh.stdout)
            self.assertIn(str(root/'netcdf/lib'),fresh.stdout)


if __name__=='__main__':
    unittest.main()
