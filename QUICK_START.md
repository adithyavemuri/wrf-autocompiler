# Quick start

## Fastest workstation path

The computer must already provide compatible `gcc`, `g++`, `gfortran`, `make`,
Perl, Git, curl, tar, `file`, sed, and find. Then run:

```bash
./quick_build.sh
```

This first performs the compiler preflight and then builds the known-good
configuration using local MPICH and netCDF:

- GNU compiler family
- distributed-memory `dmpar`
- `em_real`
- basic nesting
- WPS enabled

All downloaded sources, libraries, executables, and logs are placed under the
sibling `wrf-arw-local` directory unless `WRF_BUILD_ROOT` is set.

After completion:

```bash
. ../wrf-arw-local/activate.sh
```

## Fastest cluster path

First see what this login environment exposes:

```bash
./examples/preflight.sh
```

If the required compiler, MPI, and netCDF tools come from one module:

```bash
./examples/build_with_cluster_module.sh MODULE_NAME
```

For example, only if that exact module exists at your site:

```bash
./examples/build_with_cluster_module.sh WRF/4.7.1
```

The system path requires `nc-config`, `nf-config`, `mpicc`, and `mpif90` after
the module is loaded. Cluster module names are site-specific and cannot be
chosen universally by the script.

## Build a compatible private/custom WRF

Keep the ordinary installation untouched; choose a NEW root:

```bash
WRF_BUILD_ROOT="$PWD/../wrf-research-build" \
  bash examples/build_custom_wrf.sh \
  git@github.com:YOUR_ACCOUNT/WRF-Research.git FULL_40_CHARACTER_COMMIT_SHA
```

Replace both placeholders. Authentication must already work through Git.
The wrapper keeps GNU/local dependencies/dmpar/real-case/WPS defaults and
accepts additional compiler options after the ref. For official WRF, simply
use `./quick_build.sh` with its ordinary root instead. Do not select different
repositories or commits in one used root. No physics switches are enabled by
compiling a fork; configure them separately in your case.

## Before a long build

- Set `JOBS` lower than the CPU count when memory is limited.
- Check cluster policy before compiling on a login node.
- Allow substantial disk space and build time.
- Use a different `WRF_BUILD_ROOT` for each configuration.
- Read `LIMITATIONS.md`; successful compilation is not a forecast validation.

