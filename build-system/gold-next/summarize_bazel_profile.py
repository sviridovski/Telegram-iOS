"""Read Bazel JSON trace profiles (including Bazel 9, without analyze-profile).

Durations are overlapping event durations, not exclusive CPU or exact critical path.
Never emit arbitrary event arguments, command lines or paths.
"""
import collections
import gzip
import json
import math
import re
import sys

MAX_BYTES = 192 * 1024 * 1024
MNEMONICS = ("SwiftCompile", "SwiftCompileModule", "SwiftCompileDerivedFiles",
             "SwiftLink", "CppCompile", "CppLink", "ObjcCompile", "ObjcLink",
             "Genrule", "AppleLink", "Dsym", "AppleDsym", "Rustc", "RustLink",
             "SwiftEmitModule", "SwiftPrecompileCModule", "SwiftCompileModuleInterface",
             "SwiftCompileModuleInterfaceWithCompiler", "SwiftCompileModuleWithCompiler")
MNEMONIC = re.compile(r"\b(" + "|".join(sorted(MNEMONICS, key=len, reverse=True)) + r")\b")
LABEL = re.compile(r"(?<![A-Za-z0-9_])//(?:submodules|Telegram|third-party|Swiftgram|build-system)/?[A-Za-z0-9_./+-]*:[A-Za-z0-9_.+/-]+")
def summarize(events):
    totals = collections.defaultdict(lambda: [0, 0.0, 0.0])
    longest = []
    for event in events:
        if not isinstance(event, dict) or event.get("ph") != "X":
            continue
        dur = event.get("dur")
        if type(dur) not in (int, float) or not math.isfinite(dur) or dur < 0:
            continue
        cat = event.get("cat")
        name = event.get("name")
        if not isinstance(cat, str) or not isinstance(name, str):
            continue
        args = event.get("args")
        args = args if isinstance(args, dict) else {}
        mnemonic = args.get("mnemonic", "")
        match = MNEMONIC.search(name)
        kind = mnemonic if isinstance(mnemonic, str) and mnemonic in MNEMONICS else (match.group(1) if match else None)
        if "critical path" in cat.lower():
            category = "critical-path trace"
        elif kind:
            category = kind
        elif cat.lower() in ("action processing", "action", "action check", "action lock", "action update", "action completion"):
            category = "other action trace"
        else:
            continue
        seconds = dur / 1e6
        bucket = totals[category]
        bucket[0] += 1
        bucket[1] += seconds
        bucket[2] = max(bucket[2], seconds)
        if kind or category == "critical-path trace":
            label = None
            for candidate in (args.get("target"), args.get("targetLabel"), name):
                if isinstance(candidate, str):
                    found = LABEL.search(candidate)
                    if found:
                        label = found.group(0)[:180]
                        break
            longest.append((seconds, category, label or "(target unavailable)"))
    lines = ["Bazel profile: overlapping event durations, not exclusive CPU or exact critical path."]
    for kind, (count, total, maximum) in sorted(totals.items(), key=lambda item: (-item[1][1], item[0]))[:25]:
        lines.append(f"{kind}: {count} events; sum {total:.2f}s; max {maximum:.2f}s")
    lines.append("Longest matched events:")
    for seconds, kind, label in sorted(longest, reverse=True)[:20]:
        lines.append(f"{seconds:.2f}s {kind} {label}")
    if not totals:
        lines.append("No recognized action/critical-path trace events; no attribution inferred.")
    return lines

def self_test():
    events = [
        {"ph":"X","cat":"action processing","name":"SwiftCompile //submodules/TelegramUI:TelegramUI /secret", "dur":2500000},
        {"ph":"X","cat":"action processing","name":"unclassified password=secret", "args":{"mnemonic":"SwiftCompile"}, "dur":1500000},
        {"ph":"X","cat":"critical path component","name":"CppLink //Telegram:Swiftgram", "dur":3000000},
        {"ph":"X","cat":"action processing","name":"SwiftCompile", "dur":-5},
        {"ph":"X","cat":"action processing","name":"SwiftCompile", "dur":float("inf")},
        {"ph":"X","cat":"action processing","name":"SwiftCompile", "dur":True},
        {"ph":"B","cat":"action processing","name":"SwiftCompile", "dur":999999999},
        {"ph":"X","cat":"other","name":"password=secret", "dur":1000},
    ]
    text = "\n".join(summarize(events))
    assert "SwiftCompile: 2 events; sum 4.00s; max 2.50s" in text
    assert "critical-path trace: 1 events; sum 3.00s" in text
    assert "//submodules/TelegramUI:TelegramUI" in text
    assert "secret" not in text
    assert "No recognized" in "\n".join(summarize([]))
    print("Bazel profile parser self-test PASS")

def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        self_test()
        return
    if len(sys.argv) != 2:
        raise SystemExit("usage: summarize_bazel_profile.py PROFILE.gz | --self-test")
    try:
        with gzip.open(sys.argv[1], "rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            print("Bazel profile too large for bounded analysis; summary skipped.")
            return
        profile = json.loads(raw)
        events = profile.get("traceEvents") if isinstance(profile, dict) else profile
        if not isinstance(events, list):
            print("Bazel profile has unsupported trace structure.")
            return
        print("\n".join(summarize(events)))
    except (OSError, EOFError, ValueError, RecursionError, OverflowError):
        print("Bazel profile unavailable or malformed; summary skipped.")

if __name__ == "__main__":
    main()
