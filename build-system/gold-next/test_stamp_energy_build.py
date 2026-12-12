import pathlib
import plistlib
import tempfile
import unittest
import zipfile

from stamp_energy_build import ANCHOR, KEY, PLACEHOLDER, stamp, valid_sha, verify

SHA = "0123456789abcdef" * 2 + "01234567"


class BuildStampTests(unittest.TestCase):
    def test_stamp(self):
        self.assertEqual(stamp(ANCHOR, SHA), ANCHOR.replace(PLACEHOLDER, SHA))
        for source in ("", ANCHOR * 2, stamp(ANCHOR, SHA)):
            with self.assertRaises(ValueError):
                stamp(source, SHA)

    def test_sha(self):
        self.assertTrue(valid_sha(SHA))
        for value in (None, 42, "", PLACEHOLDER, SHA.upper(), SHA + "\n", SHA[:-1], "private/path"):
            self.assertFalse(valid_sha(value))
            with self.assertRaises(ValueError):
                stamp(ANCHOR, value)

    def test_packaged_host(self):
        with tempfile.TemporaryDirectory() as directory:
            ipa = pathlib.Path(directory) / "test.ipa"
            def write(entries):
                with zipfile.ZipFile(ipa, "w") as archive:
                    for path, value in entries:
                        archive.writestr(path, plistlib.dumps(value))
            host = "Payload/Swiftgram.app/Info.plist"
            extension = "Payload/Swiftgram.app/PlugIns/Test.appex/Info.plist"
            write([(host, {KEY: SHA}), (extension, {KEY: "ignored"})])
            verify(ipa, SHA)
            for entries in ([(host, {})], [(host, {KEY: PLACEHOLDER})], [(extension, {KEY: SHA})],
                            [(host, {KEY: SHA}), ("Payload/Other.app/Info.plist", {KEY: SHA})]):
                write(entries)
                with self.assertRaises(ValueError):
                    verify(ipa, SHA)


if __name__ == "__main__":
    unittest.main()
