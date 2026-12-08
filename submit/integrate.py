"""
Mechanical edits for a pull request that adds a new region (see the checklist in CLAUDE.md).

Every function takes the current text of a file and returns the new text. If the file does
not look as expected, it raises IntegrationError: the pull request then lists the step as open.
"""

import re


class IntegrationError(Exception):
    pass


def js_string(value):
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def add_region_to_api_test(text, region):
    """test/test.api.js: region count and sorted list of /api/parameter/regions."""
    m = re.search(
        r"(describe\('/api/parameter/regions is working'.*?)"
        r"total_count\.should\.equal\((\d+)\);(\s*)response\.result\.result\.length\.should\.equal\((\d+)\);"
        r"(\s*)response\.result\.result\.should\.deepEqual\(\[(.*?)\]\);",
        text, re.S,
    )
    if not m:
        raise IntegrationError("Liste der Regionen in test/test.api.js nicht gefunden")
    items = re.findall(r"'([^']+)'", m.group(6))
    if region in items:
        raise IntegrationError(f"Region {region} ist schon in test/test.api.js")
    indent = re.search(r"\n(\s*)'", m.group(6)).group(1)
    closing = re.search(r"\n(\s*)$", m.group(6)).group(1)
    items = sorted(items + [region])
    count = len(items)
    new = (
        f"{m.group(1)}total_count.should.equal({count});{m.group(3)}"
        f"response.result.result.length.should.equal({count});{m.group(5)}"
        "response.result.result.should.deepEqual([\n"
        + ",\n".join(indent + js_string(i) for i in items)
        + f"\n{closing}]);"
    )
    return text[:m.start()] + new + text[m.end():]


def add_changelog_entry(text, line):
    """CHANGELOG.md: line under Unreleased → Added."""
    m = re.search(r"## \[Unreleased\][^\n]*\n### Added\n", text)
    if not m:
        raise IntegrationError("Abschnitt Unreleased → Added in CHANGELOG.md nicht gefunden")
    return text[:m.end()] + f"- {line}\n" + text[m.end():]
