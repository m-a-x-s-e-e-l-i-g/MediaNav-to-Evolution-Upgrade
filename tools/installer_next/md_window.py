"""Exercise the actual MD window procedure. Windows CE itself is simulated."""
from verify_boot_recovery31 import DBootFixture, safety


def verify_messages(image):
    events = []
    vm = DBootFixture(image, {"helper_rows":[]}).vm
    vm.ranges.extend([(0x175b8,0x177f0), (0x11000,0x1114c)])
    vm.hooks[0x17eb8] = lambda m: 0  # CRT cookie check
    # Import thunks for DefWindowProcW (264) and PostQuitMessage (866).
    vm.hooks[0x17ca4] = lambda m: events.append(("default", *m.reg[4:8])) or 0
    vm.hooks[0x17c64] = lambda m: events.append(("quit", m.reg[4])) or 0
    # Simulate the installed low-level mouse hook with no other allocated state.
    vm.write(0x1b1f4, 33)
    vm.write(0x1b208, 0xf8010008)
    vm.write(0x1b1e4, 0)
    vm.write(0x1b1f8, 0)
    vm.hooks[0xf8010008] = lambda m: events.append(("unhook",m.reg[4])) or 1
    for message in (0x10, 2):  # WM_CLOSE, then the OS delivers WM_DESTROY
        vm.reg[29] = safety.STACK
        vm.reg[31] = safety.RETURN
        vm.reg[4:8] = [123, message, 0, 0]
        vm.run(0x175b8, {safety.RETURN}, limit=50000)
    assert events == [("default",123,0x10,0,0), ("unhook",33), ("quit",0)], events
    print("PASS MD forwards WM_CLOSE, unhooks and posts quit on WM_DESTROY", flush=True)
