"""Stamp the host build's source SHA before Bazel, verify final IPA metadata."""
import pathlib
import plistlib
import re
import sys
import zipfile

KEY = "GoldgramBuildSHA"
PLACEHOLDER = "0" * 40
ANCHOR = f"<key>{KEY}</key>\n    <string>{PLACEHOLDER}</string>"


def valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None and value != PLACEHOLDER


def stamp(text, sha):
    if not valid_sha(sha) or text.count(ANCHOR) != 1:
        raise ValueError("Invalid source SHA or non-unique build stamp anchor")
    return text.replace(ANCHOR, ANCHOR.replace(PLACEHOLDER, sha), 1)


def verify(ipa, sha):
    if not valid_sha(sha):
        raise ValueError("Invalid expected source SHA")
    with zipfile.ZipFile(ipa) as archive:
        hosts = [name for name in archive.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", name)]
        if len(hosts) != 1:
            raise ValueError("Expected exactly one host Info.plist")
        if plistlib.loads(archive.read(hosts[0])).get(KEY) != sha:
            raise ValueError("Packaged source SHA does not match checkout")


def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: stamp_energy_build.py stamp BUILD SHA | verify IPA SHA")
    operation, filename, sha = sys.argv[1:]
    path = pathlib.Path(filename)
    if operation == "stamp":
        path.write_text(stamp(path.read_text(encoding="utf-8"), sha), encoding="utf-8")
    elif operation == "verify":
        verify(path, sha)
    else:
        raise ValueError("Unknown operation")
    print(f"Energy source SHA {operation}: OK")


if __name__ == "__main__":
    main()
