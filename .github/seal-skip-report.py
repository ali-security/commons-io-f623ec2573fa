# Prints every test surefire skipped, with the reason the test source gives for it
# (@Disabled / @DisabledOnOs annotation or the assume* call), followed by totals.
import glob
import io
import os
import re
import sys
import xml.etree.ElementTree as ET

REPORTS = "target/surefire-reports/TEST-*.xml"
SRC = "src/test/java"
GUARD = re.compile(r"@Disabled\w*.*|@Enabled\w*.*|assume\w*\(.*")


def source_reason(classname, method):
    path = os.path.join(SRC, *classname.split(".")) + ".java"
    if not os.path.exists(path):
        return ""
    with io.open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()
    decl = re.compile(r"\bvoid\s+" + re.escape(method) + r"\s*\(")
    for idx, line in enumerate(lines):
        if not decl.search(line):
            continue
        above = [w for w in lines[max(0, idx - 4):idx] if w.strip().startswith("@")]
        below = []
        for w in lines[idx + 1:idx + 12]:
            if w.strip().startswith("@Test"):
                break
            below.append(w)
        found = [m.group(0).strip() for m in (GUARD.search(w) for w in above + below) if m]
        if "@Disabled" in found:
            found[found.index("@Disabled")] = "@Disabled (disabled upstream in the test source)"
        return "; ".join(found)
    return ""


total = failures = errors = skipped = 0
rows = []
for report in sorted(glob.glob(REPORTS)):
    suite = ET.parse(report).getroot()
    total += int(suite.get("tests", 0))
    failures += int(suite.get("failures", 0))
    errors += int(suite.get("errors", 0))
    for case in suite.iter("testcase"):
        skip = case.find("skipped")
        if skip is None:
            continue
        skipped += 1
        classname = case.get("classname", "")
        method = re.split(r"[\(\[]", case.get("name", ""))[0]
        message = (skip.get("message") or "").strip()
        guard = source_reason(classname, method)
        rows.append("SKIPPED %s#%s -- %s" % (classname, method, " | ".join(x for x in (guard, message) if x) or "no reason recorded"))

print("==== Skipped test report (%d skipped) ====" % skipped)
for row in rows:
    print(row)
print("==== Test totals: run=%d passed=%d failures=%d errors=%d skipped=%d ====" % (
    total, total - failures - errors - skipped, failures, errors, skipped))
sys.exit(0 if glob.glob(REPORTS) else 1)
