import pathlib
import subprocess
import tempfile

root = pathlib.Path(__file__).parent
def section(source, start, end):
    assert source.count(start) == source.count(end) == 1
    return source[source.index(start):source.index(end) + len(end)] + "\n"

source = (root / "GoldgramHistoryStore.swift").read_text()
block = section(source, "// BEGIN GOLDGRAM_ENERGY_WRITER_V1", "// END GOLDGRAM_ENERGY_WRITER_V1")
header = section((root / "prepare_mx.py").read_text(), "// BEGIN GOLDGRAM_WRITER_GATE_HEADER", "// END GOLDGRAM_WRITER_GATE_HEADER")
c_source = section((root / "GoldgramMetadataBridge.m").read_text(), "// BEGIN GOLDGRAM_WRITER_GATE_C", "// END GOLDGRAM_WRITER_GATE_C")
assert source.count("#if canImport(tgapiC) || canImport(Synchronization)") == 5
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    swift = p / "Writer.swift"
    swift.write_text("import Foundation\n#if canImport(tgapiC)\nimport tgapiC\n#elseif canImport(Synchronization)\nimport Synchronization\n#endif\n" + block)
    exe = p / "writer"
    args = ["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(swift), str(root / "test_energy_writer.swift")]
    subprocess.run(args + ["-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
    (p / "Gate.h").write_text("#include <stdint.h>\n" + header)
    (p / "module.modulemap").write_text('module tgapiC { header "Gate.h" export * }\n')
    (p / "Gate.c").write_text('#include "Gate.h"\n' + c_source)
    obj = p / "Gate.o"
    subprocess.run(["clang", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-c", str(p / "Gate.c"), "-o", str(obj)], check=True)
    subprocess.run(args + ["-I", str(p), str(obj), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("M16c writer compatibility PASS: actual extracted modern and legacy C11 backends")
