# MAX60 Bluetooth reconnection test

The source uses the MAX57 installer templates in the adjacent `max57` directory. Run `rebuild.ps1 -Workspace <path>` from the external MediaNav build environment with fresh stage and output paths. The original workspace needs the pinned MAX57 LGU, earlier build records and deliveries, the MAX30 payload, PE and LGU tools, Zig, WSL Ubuntu with the MIPS linker, and the offline Bluetooth and installer fixtures. The public repository alone does not include OEM binaries.

The patch keeps the original scan, observes the first automatic failure and schedules bounded retries for slot one only after list exhaustion. It compares the local and shared device addresses before each retry. Recovery state lives in process memory. The MAX51 Blue.exe remains unchanged.

The release ZIP and standalone firmware are the verified test artifacts. The published recipe resolves the sibling installer source relative to this directory and uses the public archive name. See the [release record](../../releases/7.0.6.MAX60/README.md) for scope and checks.
