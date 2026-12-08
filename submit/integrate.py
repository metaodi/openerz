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


def add_region_to_website(text, region, name, areas=None):
    """docs/assets/js/app.js: entry in REGIONS (sorted by key)."""
    m = re.search(r"var REGIONS = \{\n(.*?)\n(\s*)\};", text, re.S)
    if not m:
        raise IntegrationError("REGIONS in docs/assets/js/app.js nicht gefunden")
    body = m.group(1)
    if re.search(r"^\s*" + re.escape(js_string(region)) + ":", body, re.M):
        raise IntegrationError(f"Region {region} ist schon in docs/assets/js/app.js")
    entry_indent = re.match(r"\s*", body).group(0)
    value = "{ name: " + js_string(name) + (", areas: " + js_string(areas) if areas else "") + " }"
    entry = f"{entry_indent}{js_string(region)}: {value}"

    # top-level entries start with the indentation of the first line
    starts = [mm.start() for mm in re.finditer(r"^" + entry_indent + r"'([^']+)':", body, re.M)]
    keys = re.findall(r"^" + entry_indent + r"'([^']+)':", body, re.M)
    pos = next((s for s, k in zip(starts, keys) if k > region), None)
    if pos is None:
        # append after the last entry: add a comma to it
        body = body.rstrip() + ",\n" + entry
    else:
        body = body[:pos] + entry + ",\n" + body[pos:]
    return text[:m.start(1)] + body + text[m.end(1):]


def add_changelog_entry(text, line):
    """CHANGELOG.md: line under Unreleased → Added."""
    m = re.search(r"## \[Unreleased\][^\n]*\n### Added\n", text)
    if not m:
        raise IntegrationError("Abschnitt Unreleased → Added in CHANGELOG.md nicht gefunden")
    return text[:m.end()] + f"- {line}\n" + text[m.end():]
