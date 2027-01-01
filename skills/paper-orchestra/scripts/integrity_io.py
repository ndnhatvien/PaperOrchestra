"""Small local-only helpers for V2.1 integrity records."""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def scoped(root, relative, *, exists=True):
    """Resolve an explicit workspace-relative path without following symlinks."""
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("expected a workspace-relative POSIX path")
    path = Path(relative)
    if path.is_absolute() or path.as_posix() != relative or any(
        part in ("..", ".") for part in relative.split("/")
    ):
        raise ValueError(f"unsafe path: {relative}")
    root = Path(root).resolve()
    target = root / path
    if target.resolve() != target or not target.resolve().is_relative_to(root):
        raise ValueError(f"symlink or outside workspace: {relative}")
    if target == root or (exists and not target.is_file()):
        raise ValueError(f"missing file: {relative}")
    return target


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def load_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError(f"nonfinite JSON value: {value}")

    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=unique, parse_constant=invalid)


def atomic_json(path, record):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=path.parent, delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(record, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing {label}")
    return value
