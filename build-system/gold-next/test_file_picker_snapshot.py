"""Exercise the actual EN-02 replacement; no private data or iOS device required."""
import ast
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(__file__).with_name('prepare_mx.py').read_text()
module = ast.parse(source)
names = {'FILE_PICKER_BEFORE', 'FILE_PICKER_AFTER'}
selected = [n for n in module.body if
            (isinstance(n, ast.Assign) and len(n.targets) == 1 and
             isinstance(n.targets[0], ast.Name) and n.targets[0].id in names) or
            (isinstance(n, ast.FunctionDef) and n.name == 'patch_file_picker')]
assert len(selected) == 3
scope = {}
exec(compile(ast.Module(body=selected, type_ignores=[]), '<EN-02 patch>', 'exec'), scope)
before, after = (scope[n] for n in ('FILE_PICKER_BEFORE', 'FILE_PICKER_AFTER'))
patch = scope['patch_file_picker']
assert patch('prefix\n' + before + '\nsuffix') == 'prefix\n' + after + '\nsuffix'
for bad in ('', before + before, after):
    try:
        patch(bad)
    except SystemExit as error:
        assert 'anchor mismatch' in str(error)
    else:
        raise AssertionError('unexpected source accepted')
# Compile and run exactly the replacement loop with an owned snapshot fixture.
# Old count/fill race is reproduced without deliberately invoking undefined behavior.
mock = r'''
#include <cassert>
#include <cstdlib>
#include <vector>
using Class = int *;
#define __unsafe_unretained
#define Nil nullptr
struct NSString {};
static NSString name;
static int a = 1, b = 2, c = 3;
static std::vector<Class> registered;
static unsigned names = 0, frees = 0, copies = 0;
static bool fail = false, grow = false;
static Class *allocated = nullptr;
static Class *objc_copyClassList(unsigned *count) {
    ++copies;
    if (fail) { *count = 0; return nullptr; }
    *count = static_cast<unsigned>(registered.size());
    allocated = static_cast<Class *>(std::malloc(sizeof(Class) * (*count + 1)));
    assert(allocated);
    for (unsigned i = 0; i < *count; ++i) allocated[i] = registered[i];
    if (grow) registered.push_back(&c); // registration after snapshot
    return allocated;
}
static NSString *NSStringFromClass(Class cls) {
    assert(cls && allocated);
    ++names;
    return &name;
}
static void release_snapshot(Class *p) {
    assert(p == allocated && p);
    ++frees;
    std::free(p);
    allocated = nullptr;
}
#define free release_snapshot
static void scan() {
''' + after + r'''
        (void)className;
    }
    (void)DocumentPickerViewController;
    (void)LegacyICloudFileController;
    free(classes);
}
#undef free
int main() {
    // objc_getClassList(NULL, 0) could see one, then the fill returns two.
    registered = {&a};
    auto old_capacity = registered.size();
    registered.push_back(&b);
    assert(registered.size() > old_capacity);
    grow = true;
    scan();
    assert(names == 2 && frees == 1 && copies == 1 && !allocated);
    assert(registered.size() == 3); // late class not visited outside the snapshot
    grow = false;
    registered = {&a, nullptr, &b};
    scan();
    assert(names == 4 && frees == 2 && copies == 2 && !allocated);
    registered.clear();
    scan(); // zero count with an owned, non-null allocation
    assert(names == 4 && frees == 3 && copies == 3 && !allocated);
    fail = true;
    scan(); // null allocation: no dereference or free
    assert(names == 4 && frees == 3 && copies == 4 && !allocated);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    fixture = tmp / 'snapshot.cpp'
    fixture.write_text(mock)
    binary = tmp / 'snapshot'
    subprocess.run(['c++', '-std=c++17', str(fixture), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
    if sys.platform == 'darwin':
        # Verify the actual SDK signature and ownership in ObjC++ under both modes.
        fixture = tmp / 'snapshot.mm'
        fixture.write_text('#import <Foundation/Foundation.h>\n#import <objc/runtime.h>\n'
                           '#include <stdlib.h>\nstatic void scan() {\n' + after + '\n'
                           '(void)className;\n}\nfree(classes);\n}\n')
        sdk = subprocess.check_output(['xcrun', '--sdk', 'iphoneos', '--show-sdk-path'], text=True).strip()
        for arc in ('-fobjc-arc', '-fno-objc-arc'):
            subprocess.run(['xcrun', '--sdk', 'iphoneos', 'clang++', '-target', 'arm64-apple-ios15.0',
                            '-isysroot', sdk, '-fsyntax-only', arc, str(fixture)], check=True)
        print('EN-02 iPhone SDK ARC/non-ARC ownership syntax passed')
    else:
        print('EN-02 iPhone SDK syntax not available on this runner')
print('EN-02 snapshot fixture: anchor, growth, nil, zero, free and late registration passed')
