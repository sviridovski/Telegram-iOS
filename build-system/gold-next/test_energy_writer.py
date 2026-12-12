import pathlib
import subprocess
import tempfile

root = pathlib.Path(__file__).parent
source = (root / "GoldgramHistoryStore.swift").read_text()
start = "// BEGIN GOLDGRAM_ENERGY_WRITER_V1"
end = "// END GOLDGRAM_ENERGY_WRITER_V1"
assert source.count(start) == source.count(end) == 1
block = source[source.index(start):source.index(end) + len(end)] + "\n"
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    swift = p / "Writer.swift"
    swift.write_text("import Foundation\nimport Synchronization\n" + block)
    exe = p / "writer"
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-warnings-as-errors", str(swift), str(root / "test_energy_writer.swift"), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
