"""Exercise symbol selection on a staged IPA with two Bazel configurations."""
from pathlib import Path
import plistlib
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from collect_dsyms import collect, verify_final


def check_output(args, text):
    return args[-1].read_text()


def run(args, check):
    with ZipFile(args[-1], "w") as archive:
        for path in args[-2].rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(args[-2]))


def rejected(fn, expected):
    try:
        fn()
    except SystemExit as error:
        assert expected in str(error), str(error)
    else:
        raise AssertionError(f"Invalid symbols accepted: {expected}")


with tempfile.TemporaryDirectory() as temp, patch("collect_dsyms.subprocess.check_output", check_output), patch("collect_dsyms.subprocess.run", run):
    root = Path(temp)
    app = root / "Swiftgram.app"
    out = root / "bazel-out"
    archive = root / "symbols.zip"
    for index, name in enumerate(("Swiftgram", "PostboxFramework", "TelegramCoreFramework")):
        bundle = app if index == 0 else app / "Frameworks" / (name + ".framework")
        bundle.mkdir(parents=True)
        (bundle / "Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable": name}))
        uuid = f"UUID: 00000000-0000-0000-0000-{index:012x} (arm64)"
        if index == 0:
            uuid += "\nUUID: 10000000-0000-0000-0000-000000000000 (arm64e)"
        (bundle / name).write_text(uuid)
        for config in ("wrong", "matching"):
            dwarf = out / config / "bin/Telegram" / (bundle.name + ".dSYM") / "Contents/Resources/DWARF" / name
            dwarf.parent.mkdir(parents=True)
            dwarf.write_text(uuid if config == "matching" else uuid.replace("arm64", "x86_64"))
    collect(app, out, archive)
    symbols = root / "unpacked"
    with ZipFile(archive) as zipped:
        assert len(zipped.read("UUIDs.txt").splitlines()) == 4
        zipped.extractall(symbols)
    assert verify_final(app, symbols) == 4
    target = next(symbols.glob("*.dSYM/Contents/Resources/DWARF/TelegramCoreFramework"))
    original = target.read_text()
    target.write_text(original.replace("000000000002", "000000000003"))
    rejected(lambda: verify_final(app, symbols), "TelegramCoreFramework")
    target.write_text(original)
    duplicate = symbols / "duplicate.dSYM/Contents/Resources/DWARF/TelegramCoreFramework"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text(original)
    rejected(lambda: verify_final(app, symbols), "TelegramCoreFramework")
    duplicate.unlink()
    target.unlink()
    rejected(lambda: verify_final(app, symbols), "TelegramCoreFramework")
    target.write_text(original)
    manifest = symbols / "UUIDs.txt"
    original_manifest = manifest.read_text()
    manifest.write_text(original_manifest + original_manifest.splitlines()[0] + "\n")
    rejected(lambda: verify_final(app, symbols), "manifest differs")
    manifest.write_text(original_manifest)
    assert verify_final(app, symbols) == 4
    dwarf.unlink()
    rejected(lambda: collect(app, out, archive), "TelegramCoreFramework")
print("EN-01 mandatory symbol fixtures: multi-slice, wrong UUID, duplicate, missing, manifest, recovery passed")
