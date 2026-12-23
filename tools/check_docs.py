"""Check local inline Markdown links and ATX heading anchors without network access."""

from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def documents():
    if (ROOT / ".git").exists():
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
            cwd=ROOT,
        ).decode().split("\0")
        return sorted(ROOT / name for name in paths if name and (ROOT / name).is_file())
    return sorted(p for p in ROOT.rglob("*.md")
                  if not {"build", "install", "log"}.intersection(p.relative_to(ROOT).parts))


def markdown(path):
    """Yield prose lines, excluding fenced blocks and inline code examples."""
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
            continue
        yield number, line


def headings(path):
    anchors = set()
    for _, line in markdown(path):
        match = re.match(r" {0,3}#{1,6}\s+(.+)", line)
        if match:
            base = re.sub(r"[^\w -]", "", match[1].strip().lower()).replace(" ", "-")
            slug = base
            suffix = 0
            while slug in anchors:
                suffix += 1
                slug = f"{base}-{suffix}"
            anchors.add(slug)
    return anchors


def main():
    docs = documents()
    anchors = {path: headings(path) for path in docs}
    errors = []
    count = 0
    for path in docs:
        for number, line in markdown(path):
            line = re.sub(r"(`+)(.+?)\1", "", line)
            for link in re.findall(r"\]\(<?([^\s)>]+)>?(?:\s+\"[^\"]*\")?\)", line):
                parts = urlsplit(link)
                if parts.scheme or parts.netloc:
                    continue
                count += 1
                target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
                if not target.is_relative_to(ROOT) or not target.exists():
                    reason = "missing file or outside repository"
                elif (target.suffix == ".md" and parts.fragment
                      and unquote(parts.fragment) not in anchors.get(target, set())):
                    reason = "missing heading"
                else:
                    continue
                errors.append(f"{path.relative_to(ROOT)}:{number}: {reason}: {link}")
    for error in errors:
        print(error, file=sys.stderr)
    print(f"Checked {count} local links in {len(docs)} Markdown files, {len(errors)} errors.")
    return int(bool(errors) or not docs)


if __name__ == "__main__":
    sys.exit(main())
