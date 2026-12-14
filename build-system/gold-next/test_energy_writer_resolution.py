"""EN04b: test the actual bridge against complete/partial resident C dylibs."""
from pathlib import Path
import tempfile
import subprocess
import sys
root = Path(__file__).resolve().parents[2]
bridge = root / "submodules/Postbox/Sources/GoldgramEnergyWriterBridge.swift"
source = bridge.read_text()
assert 'RTLD_NOW | RTLD_NOLOAD | RTLD_LOCAL' in source
assert 'Bundle.main.privateFrameworksURL?.appendingPathComponent("Mx.dylib").path' in source
fixture = """
import Foundation
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif
let complete = CommandLine.arguments[1], partial = CommandLine.arguments[2]
precondition(ggEnergyResolveResidentWriter(nil) == nil)
precondition(ggEnergyResolveResidentWriter(complete) == nil)
precondition(ggEnergyResolveResidentWriter(partial) == nil)
precondition(dlopen(complete, RTLD_NOW | RTLD_NOLOAD) == nil)
let partialHandle = dlopen(partial, RTLD_NOW | RTLD_LOCAL)!
precondition(ggEnergyResolveResidentWriter(partial) == nil)
let localHandle = dlopen(complete, RTLD_NOW | RTLD_LOCAL)!
let localIsHidden = ggEnergyResolveResidentWriter(nil) == nil
#if canImport(Glibc)
precondition(localIsHidden)
#endif
for _ in 0..<100 {
    let source = ggEnergyResolveResidentWriter(complete)!
    precondition(source.configure(42, active: true))
    precondition(!source.configure(43, active: true))
    if localIsHidden { precondition(ggEnergyResolveResidentWriter(partial) == nil) }
}
dlclose(localHandle); dlclose(partialHandle)
let globalHandle = dlopen(complete, RTLD_NOW | RTLD_GLOBAL)!
precondition(ggEnergyResolveResidentWriter(nil)?.configure(42, active: true) == true)
dlclose(globalHandle)
print("EN04b resident writer resolver PASS: unloaded, partial, local, global, 100 repeats")
"""
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    suffix = ".dylib" if sys.platform == "darwin" else ".so"
    flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]
    configure = "#include <stdint.h>\nint32_t goldgram_energy_writer_configure_v1(uint64_t g, int32_t a) { return g == 42 && a == 1; }\n"
    snapshot = "int32_t goldgram_energy_writer_snapshot_v1(uint64_t g, void *reply) { return 0; }\n"
    for name, code in [("complete", configure + snapshot), ("partial", configure)]:
        src = p / (name + ".c")
        src.write_text(code)
        subprocess.run(["cc", *flags, str(src), "-o", str(p / (name + suffix))], check=True)
    main = p / "main.swift"
    main.write_text(fixture)
    exe = p / "resolver"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(bridge), str(main), "-o", str(exe)], check=True)
    subprocess.run([str(exe), str(p / ("complete" + suffix)), str(p / ("partial" + suffix))], check=True)
