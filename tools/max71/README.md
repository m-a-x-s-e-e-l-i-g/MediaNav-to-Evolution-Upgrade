# MAX71 | Windows CE from System settings

[Issue #116](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/116) · [Parked hardware test](TEST-PLAN.md)

The pinned MAX68 image supplies the Bluetooth fixes and existing application set. MAX71 has its own update receipts. The image retains 1,916 members byte for byte, including DBoot, the OS image and the MCU payload. It changes AppMain, the diagnostics version, version file, installer, updater and recovery menu, and adds MaxDesktop.exe.

## Control and return path

- The System constructor creates the new button only after the existing controls and capacity checks succeed. The right edge remains at x=704 in both Eco layouts. The logger status and toggle use the remaining left area. Event 0x4d5b only launches the fixed internal helper from the active second page. The native startup and logger handlers retain their existing events.
- The helper finds the running AppMain window by its registered class, presents an OK/Cancel prompt with Cancel as default and creates a single return window. It reuses Explorer or starts the ROM copy, then waits up to eight seconds for DesktopExplorerWindow and HHTaskBar. It checks the return button is visible before lowering AppMain. A timer detects shell loss or MediaNav regaining focus.
- Returning raises the same AppMain window. A failed activation leaves the control available to retry. The taskbar is hidden on return if it was absent or hidden before entry. Explorer and open folders can remain resident. The helper does not terminate tasks, change boot flags or write settings.

## Reproduce

Use the MediaNav research workspace with the pinned MAX68 build and earlier firmware records, the 7.0.5 MD ROM exports, the prior MIPS and installer test harnesses, Zig, WSL with the MIPS linker, and the existing PC LGU utilities. From this checkout run the following with fresh destinations.

```powershell
& ./tools/max71/rebuild.ps1 -Workspace $MediaNavWorkspace -Stage build/max71-rebuild -Output build/max71-rebuild-delivery
```

The tests execute MIPS instructions from the output with simulated native controls, CE APIs and storage. They check ABI preservation, relocation, helper startup and failures, Bluetooth, startup selections, upgrade handoff, interrupted application transactions and package contents. They cannot establish actual screen stacking, redraw timing, physical touch behavior, available memory with Explorer resident, vehicle events, flash durability or boot behavior. No on-unit test has been performed. Keep the corresponding SnurkPlayer source archive alongside any test ZIP.
