"""Validate the two numeric Energy Monitor v1 C exports on arm64."""
import subprocess
import sys

REQUIRED = {
    "_goldgram_energy_writer_configure_v1",
    "_goldgram_energy_writer_snapshot_v1",
}


def missing_symbols(output):
    return REQUIRED - set(output.splitlines())


def self_test():
    configure, snapshot = sorted(REQUIRED)
    assert not missing_symbols(f"{configure}\n{snapshot}\n_other\n")
    assert missing_symbols(f"{configure}\n") == {snapshot}
    assert missing_symbols(f"{configure}_old\n{snapshot}\n") == {configure}
    assert missing_symbols("") == REQUIRED
    print("Energy writer ABI parser: 4 checks passed")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_energy_writer_abi.py DYLIB | --self-test")
    if sys.argv[1] == "--self-test":
        self_test()
        return
    output = subprocess.check_output(
        ["xcrun", "nm", "-arch", "arm64", "-gUj", sys.argv[1]], text=True
    )
    missing = missing_symbols(output)
    if missing:
        raise SystemExit("Missing Energy writer v1 exports: " + ", ".join(sorted(missing)))
    print("OK Energy writer v1 arm64 symbols (runtime resolution still unverified)")


if __name__ == "__main__":
    main()
