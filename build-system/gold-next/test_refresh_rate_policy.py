"""Compile the actual policy model and verify its wiring without UIKit mocks."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
def read(path):
    return (root / path).read_text()

policy = read("submodules/Display/Source/GoldgramRefreshRatePolicy.swift")
model = policy.split("// BEGIN GOLDGRAM_REFRESH_RATE_MODEL\n", 1)[1].split("// END GOLDGRAM_REFRESH_RATE_MODEL", 1)[0]
fixture = """
let drivers: [GoldgramRefreshRateDriver] = [.shared, .list, .coreList, .animation, .listAnimation]
for driver in drivers {
    precondition(driver.bounds(nominal: 60, phone: true, limited: true) == nil)
    precondition(driver.bounds(nominal: 60, phone: true, limited: false) == nil)
    for nominal: Float in [80, 90, 120, 144] {
        let low = driver.bounds(nominal: nominal, phone: true, limited: true)!
        let high = driver.bounds(nominal: nominal, phone: true, limited: false)!
        precondition(low.minimum == 30 && low.maximum == 60 && low.preferred == 60)
        precondition(high.minimum == 30 && high.maximum == nominal && high.preferred == nominal)
        let padOn = driver.bounds(nominal: nominal, phone: false, limited: true)!
        let padOff = driver.bounds(nominal: nominal, phone: false, limited: false)!
        precondition(padOn.minimum == padOff.minimum && padOn.maximum == padOff.maximum && padOn.preferred == padOff.preferred)
        precondition(padOn.maximum == nominal)
    }
}
print("Refresh range model passed")
"""
with tempfile.TemporaryDirectory() as temp:
    src = Path(temp) / "main.swift"
    src.write_text(model + "\n" + fixture)
    exe = Path(temp) / "refresh"
    subprocess.run(["swiftc", "-swift-version", "5", "-warnings-as-errors", str(src), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
assert "defaults.object(forKey: key) == nil ? true" in policy
assert policy.count("NSHashTable<CADisplayLink>.weakObjects()") == 3
assert "UserDefaults.standard.set(value, forKey: key)" in policy
assert "isPaused =" not in policy and "CADisplayLink(target:" not in policy
shared = read("submodules/Display/Source/DisplayLinkAnimator.swift")
assert "register(displayLink, driver: .shared)" in shared
assert "itemDuration = max(Double(secondsPerFrame), duration)" in shared
lists = read("submodules/Display/Source/ListView.swift")
assert "register(self.displayLink, driver: .list)" in lists
assert lists.count("GoldgramRefreshRatePolicy.range(for: .listAnimation)") == 7
core = read("submodules/TelegramUI/Components/CoreList/CoreListDemo/PhysicsScrollEngine.swift")
assert core.count("register(link, driver: .coreList)") == 2
assert "core.step(dtMs: dtMs)" in core
assert "CADisableMinimumFrameDurationOnPhone</key>\n    <true/>" in read("Telegram/BUILD")
panel = read("submodules/ChatListUI/Sources/GoldgramEnergyPanel.swift")
assert "guard configurable, UIDevice.current.userInterfaceIdiom == .phone" in panel
assert "GoldgramRefreshRatePolicy.setLimited(sender.isOn)" in panel
print("Refresh rate integration guards passed")
