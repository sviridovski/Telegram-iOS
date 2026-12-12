"""EN-02: exercise exact preparation anchors and the count-race model."""
import ast
from pathlib import Path

source = Path(__file__).with_name("prepare_mx.py").read_text()
node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "goldgram_patch_file_picker_snapshot")
ns = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), "<EN-02 patch>", "exec"), ns)
patch = ns[node.name]
old = "\t\tint numClasses = objc_getClassList(NULL, 0);\n\t\tClass *classes = (__unsafe_unretained Class *)malloc(sizeof(Class) * numClasses);\n\t\tnumClasses = objc_getClassList(classes, numClasses);"
loop = "\t\tfor (int i = 0; i < numClasses; i++) {\n\t\t\tClass cls = classes[i];\n\t\t\tNSString *className = NSStringFromClass(cls);"
fixture = old + "\n" + loop + "\n\t\t}\n\t\tfree(classes);\n\t\t%init();\n"
new = patch(fixture)
assert new == "\t\tunsigned int numClasses = 0;\n\t\t__unsafe_unretained Class *classes = objc_copyClassList(&numClasses);\n\t\tif (classes == NULL) {\n\t\t\tcustomLog2(@\"Failed to find required classes.\");\n\t\t\treturn;\n\t\t}\n\t\tfor (unsigned int i = 0; i < numClasses; i++) {\n\t\t\tClass cls = classes[i];\n\t\t\tif (cls == Nil) continue;\n\t\t\tNSString *className = NSStringFromClass(cls);\n\t\t}\n\t\tfree(classes);\n\t\t%init();\n"
for invalid in (fixture.replace(old, ""), fixture + old, fixture.replace(loop, ""), new, fixture.replace("free(classes);", ""), fixture.replace("%init();", "%init(); %init();")):
    try:
        patch(invalid)
    except SystemExit:
        pass
    else:
        raise AssertionError("Unexpected source accepted")
# Model documented legacy return value: total registered classes can exceed capacity.
initial = ["A", "B"]
registered = initial + ["C"]
old_capacity, old_reported = len(initial), len(registered)
assert old_reported > old_capacity
try:
    for i in range(old_reported):
        initial[i]
except IndexError:
    pass
else:
    raise AssertionError("Legacy race not reproduced")
# Copy returns the array and count of the SAME snapshot; later registration is irrelevant.
def scan(snapshot, after_registration):
    if snapshot is None:
        return []
    count = len(snapshot)
    return [snapshot[i] for i in range(count) if snapshot[i] is not None]
assert scan(None, ["A"]) == []
assert scan([], ["A"]) == []
assert scan(registered, registered + ["D"]) == registered
assert scan(["A", None], ["A", "B"]) == ["A"]
assert scan(initial, registered) == initial
print("EN-02 snapshot fixture passed: anchor guards, old count race, null, empty, registration, nil")
