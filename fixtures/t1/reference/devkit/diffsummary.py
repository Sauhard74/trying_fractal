"""Summarize a unified diff: per-file and total addition/deletion counts."""


def _strip_prefix(path):
    """Strip one leading ``a/`` or ``b/`` prefix from a diff path."""
    if path.startswith(("a/", "b/")):
        return path[2:]
    return path


def summarize(text):
    """Parse unified-diff *text*.

    Returns ``(per_file, total_adds, total_dels)`` where ``per_file`` is a
    list of ``(path, adds, dels)`` tuples sorted by path.
    """
    counts = {}
    current = None
    old_path = None
    for line in text.splitlines():
        if line.startswith("--- "):
            old_path = line[4:]
        elif line.startswith("+++ "):
            new_path = line[4:]
            path = new_path if new_path != "/dev/null" else old_path
            current = _strip_prefix(path)
            counts.setdefault(current, [0, 0])
        elif (
            current is not None
            and line.startswith("+")
            and not line.startswith("+++")
        ):
            counts[current][0] += 1
        elif (
            current is not None
            and line.startswith("-")
            and not line.startswith("---")
        ):
            counts[current][1] += 1
    per_file = sorted((path, a, d) for path, (a, d) in counts.items())
    total_adds = sum(a for _, a, _ in per_file)
    total_dels = sum(d for _, _, d in per_file)
    return per_file, total_adds, total_dels


def format_summary(per_file, total_adds, total_dels):
    """Render the exact diffsummary output (ends with a trailing newline)."""
    lines = [f"{path}: +{a} -{d}" for path, a, d in per_file]
    lines.append(f"total: +{total_adds} -{total_dels} in {len(per_file)} files")
    return "\n".join(lines) + "\n"
