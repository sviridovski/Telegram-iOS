"""Build the offline goldGPT token directory from tracked public text only."""
import functools
import hashlib
import tarfile
import tempfile
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

extensions = set("swift h m mm c cpp cc cxx hpp py js ts tsx kt go rs md txt strings stringsdict xcstrings json xml plist storyboard xib bzl bazel sh yml yaml xcconfig proto tl java kts gradle rb lua dart cs php scala html css scss jsx mjs cjs toml cmake inl hxx hh ipp metal glsl vert frag asm s bazelrc bzlmod xcscheme pbxproj xcworkspacedata graphql sql".split())
blocked = re.compile(r"credential|secret|privatekey|id_rsa|id_ed25519|github_pat_|password|apikey|api_key|keychain", re.I)
sensitive = re.compile(rb"github_pat_[a-z0-9_]{16,}|gh[pousr]_[a-z0-9]{16}|sk-[a-z0-9_-]{18}|-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[A-Z0-9]{16}", re.I)
words = re.compile(r"[^\W_]{3,64}")
camel = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

@functools.lru_cache(maxsize=131072)
def fingerprint(word):
    value = 2166136261
    for byte in word.encode():
        value = (value ^ byte) * 16777619 & 0xffffffff
    return value

# Names of declarations, distinct from mentions. Hints are rechecked against pinned source.
declarations = re.compile(r"(?m)^[ \t]*(?:(?:public|private|fileprivate|internal|open|final|static|class|override|mutating|nonmutating|nonisolated|distributed|async|export|abstract|unsafe|pub)\s+)*(?:func|def|function|fn|class|struct|enum|protocol|actor|typealias|interface|extension)\s+([A-Za-z_][A-Za-z0-9_]*)\b")
def tokens(source):
    found = set()
    for word in set(words.findall(source)):
        for part in [word] + (camel.split(word) if not word.islower() else []):
            if len(part) >= 3:
                item = part.lower().replace("ё", "е")
                found.add(fingerprint(item))
                if len(item) > 5 and 'а' <= item[0] <= 'я':
                    found.add(fingerprint(item[:5]))
    found.update(fingerprint('definition:' + name.lower()) for name in declarations.findall(source))
    return sorted(found)

def allowed(path):
    return (not blocked.search(str(path)) and not any(p.startswith('.') for p in path.parts)
            and (path.suffix.lower()[1:] in extensions or path.name in {'BUILD','WORKSPACE','Makefile','Podfile'}))

def documentation():
    ref = 'refs/remotes/origin/goldgram-project-docs'
    with tempfile.TemporaryFile() as tmp:
        try:
            subprocess.run(['git','archive',ref,'docs/goldgram/'],stdout=tmp,check=True,timeout=90)
            tmp.seek(0)
            with tarfile.open(fileobj=tmp,mode='r:') as archive:
                for f in archive:
                    if f.isfile() and f.name.endswith('.md') and allowed(Path(f.name)) and 0 < f.size <= 2000000:
                        yield archive.extractfile(f).read()
        except (subprocess.SubprocessError,tarfile.TarError):
            print("G03: documentation snapshot unavailable, use paths and on-demand reads")

def build(output):
    rows = subprocess.check_output(['git','ls-files','--stage','-z']).split(b'\0')
    seen = set()
    with output.open('wb') as out:
        out.write(b'GG03')
        for row in rows:
            if not row:
                continue
            meta, name = row.split(b'\t', 1)
            mode, sha, stage = meta.split()
            path = Path(name.decode('utf8', 'surrogateescape'))
            if mode not in (b'100644', b'100755') or stage != b'0' or sha in seen or not allowed(path):
                continue
            if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 2000000:
                continue
            raw = path.read_bytes()
            if b'\0' in raw or sensitive.search(raw):
                continue
            if hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest().encode() != sha:
                continue
            try:
                keys = tokens(raw.decode())
            except UnicodeDecodeError:
                continue
            seen.add(sha)
            out.write(sha + struct.pack('<I', len(keys)) + struct.pack('<%dI' % len(keys), *keys))
        for raw in documentation():
            sha = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest().encode()
            if sha in seen or b'\0' in raw or sensitive.search(raw):
                continue
            try:
                keys = tokens(raw.decode())
            except UnicodeDecodeError:
                continue
            seen.add(sha)
            out.write(sha + struct.pack('<I', len(keys)) + struct.pack('<%dI' % len(keys), *keys))
    print("goldGPT G03 indexed", len(seen), "blobs,", output.stat().st_size, "bytes")
    if not seen:
        raise ValueError("empty source directory")

if __name__ == '__main__':
    target = Path(sys.argv[1])
    if len(sys.argv) == 2:
        build(target)
    if len(sys.argv) > 2:
        with zipfile.ZipFile(sys.argv[2], 'a', compression=zipfile.ZIP_DEFLATED) as ipa:
            hosts = [p.rsplit('/',1)[0] for p in ipa.namelist() if re.fullmatch(r'Payload/[^/]+\.app/Info\.plist',p)]
            if len(hosts) != 1:
                raise ValueError("expected one host app")
            ipa.write(target, hosts[0] + '/GoldSearch.ggi')
