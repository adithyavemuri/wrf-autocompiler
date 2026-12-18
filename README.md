# Rootless WRF-ARW and WPS builder

`build_wrf.sh` builds WRF-ARW below a user-owned directory. It never calls
`sudo` or a system package manager. The known-good default remains GNU,
locally built MPICH/netCDF, `dmpar`, `em_real`, basic nesting, and WPS.

```bash
./build_wrf.sh --preflight
./build_wrf.sh
```

For the shortest known-good path:

```bash
./quick_build.sh
```

See [QUICK_START.md](QUICK_START.md) for workstation and cluster setup.

## Official WRF or a research fork

With no source options, this still builds official `wrf-model/WRF` at
`v${WRF_VERSION}` (default `v4.7.1`). To compile a compatible fork instead,
choose a separate build root and supply its repository and full commit:

```bash
WRF_BUILD_ROOT="$PWD/../wrf-research-build" ./build_wrf.sh \
  --wrf-repository git@github.com:YOUR_ACCOUNT/WRF-Research.git \
  --wrf-ref FULL_40_CHARACTER_COMMIT_SHA \
  --compiler gnu --dependencies local --parallel dmpar --wps yes
```

Replace the repository and SHA placeholders. Private access uses your existing
Git/SSH credentials; never embed tokens in URLs. A local Git repository path,
tag or branch is also supported. Only committed source is imported, not local
working edits. `examples/build_custom_wrf.sh` provides the editable wrapper.
WPS still comes from its official repository. Source selection does not enable
custom physics: that is configured in the run's namelist.

On hosts without `/bin/csh`, the copied WRF/WPS script shebangs use the
available `tcsh`/`csh` from PATH, including an existing user-local toolchain.
This changes only the disposable source checkout; no system shell is installed.

The requested repository/ref and resolved commit are recorded in the manifest.
WRF and WPS reuse fingerprints include WRF source identity. Existing checkouts
are never reset or switched to another commit: use a new build root. A branch
is frozen at its first checkout in that root, not fetched anew on every run.
Older configuration fingerprints need a one-time `--reconfigure` for the SAME
source, or preferably a new root. See [source selection details](docs/HOW_IT_WORKS.md#source-selection).

Inspect detected compilers and cluster modules:

```bash
./build_wrf.sh --preflight --list-modules
```

Use an already installed compiler/MPI/netCDF environment:

```bash
./build_wrf.sh --module gcc/12 --compiler gnu --dependencies system
```

Choose another WRF configuration:

```bash
./build_wrf.sh \
  --compiler gnu \
  --dependencies local \
  --parallel smpar \
  --target em_real \
  --nesting basic \
  --wps yes
```

Intel/oneAPI and NVIDIA HPC compiler discovery is supported at preflight and
configure-menu selection. Since those paths have not been compiled end to end
on this machine, first run `--preflight --compiler intel` or
`--preflight --compiler nvhpc`, then review `--configure-help`.

Important controls:

- `--compiler auto|gnu|intel|nvhpc`
- `--dependencies local|system|auto`
- `--parallel serial|smpar|dmpar|dm+sm`
- `--target em_real` or another WRF compile target
- `--wrf-repository URL_OR_LOCAL_PATH` and `--wrf-ref TAG_BRANCH_OR_SHA`
- `--nesting none|basic|preset|vortex|NUMBER`
- `--wps auto|yes|no`
- `--module NAME`
- `--wrf-option NUMBER` and `--wps-option NUMBER` to override menu discovery
- `--reconfigure` to explicitly clean and rebuild generated objects

Each successful build records a configuration fingerprint. If existing
binaries do not match the requested compiler, dependency source, parallel mode,
target, nesting, or configure entry, the script stops. Use a separate
`WRF_BUILD_ROOT` to retain both configurations, or pass `--reconfigure` when
discarding the old generated objects is intentional.

Optional TEB is available only in a compatible research WRF source, not stock
WRF. With `WRF_TEB=1`, point `TEB_PATH` to an already built matching TEB library
and follow that source's build instructions. The fingerprint includes the
library path and SHA-256, preventing reuse after a library change. Ordinary
official WRF builds need neither setting. WRF-Forge can build the pinned TEB
library automatically before calling this independent compiler script.
For hybrid WRF (`dm+sm`), the compiler also links WPS against WRF's OpenMP
runtime. When using existing user-local dependencies, the generated activation
file retains their MPI launcher, netCDF and optional TEB paths so it works from
a fresh shell rather than relying on the build shell's temporary exports.

The default output is the sibling directory `../wrf-arw-local`. After a
successful build:

```bash
. ../wrf-arw-local/activate.sh
```

The proven configuration is WRF 4.7.1 `em_real`, GNU `dmpar`, basic nesting,
MPICH 4.2.3, classic netCDF-C 4.7.2, netCDF-Fortran 4.5.2, and WPS 4.6.0.

The alternative paths increase user control but are not all proven
configurations. Read [LIMITATIONS.md](LIMITATIONS.md) before using it on a
different workstation or cluster.

For a plain-language explanation of every stage, dependency choice, rebuild
rule, and configuration example, see [HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

Ready-to-edit examples are under `examples/`:

- `preflight.sh`: detect modules and compilers without downloading;
- `build_local_gnu.sh`: reproduce the known-good local GNU configuration;
- `build_with_cluster_module.sh MODULE_NAME`: use a cluster-provided stack.
- `build_custom_wrf.sh REPOSITORY REF`: compile a chosen fork in your explicit
  `WRF_BUILD_ROOT`; default builds remain available through `build_local_gnu.sh`.

Before publishing, complete [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).

Offline menu-selection regression tests (no compiler or downloads required):

```bash
python3 -m unittest discover -s tests -v
```

These check configure-menu selection and local-Git source selection, full SHA
fetching, cache guards and Forge's pinned-checkout handoff. They use synthetic
repositories, not weather simulations, and do not replace fresh compilation.

## License

The build automation in this repository is released under the
[MIT License](LICENSE). WRF, WPS, compilers, and downloaded dependencies remain
subject to their respective upstream licenses.
