#!/usr/bin/env python3
"""Prepare local redacted batches from a user-approved manifest.

No raw logs are sent anywhere. Redaction is best effort; human inspection of
every sanitized batch is mandatory before any host-model call.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

SECRET = re.compile(r"""(?im)(?P<name>\b(?:[A-Za-z0-9_]*(?:api[_-]?key|secret|token|password|passwd|authorization|credential)[A-Za-z0-9_]*)\b["']?\s*[:=]\s*)(?:"[^"\n]*"|'[^'\n]*'|[^\s,;}]+)""")
PRIVATE = re.compile(r"-----BEGIN [^-\n]*PRIVATE KEY-----.*?-----END [^-\n]*PRIVATE KEY-----", re.S)
TOKEN = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{12,}|AKIA[A-Z0-9]{16})\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")


def redact(text):
    text = PRIVATE.sub("[REDACTED PRIVATE KEY]", text)
    text = BEARER.sub("Bearer [REDACTED]", text)
    text = SECRET.sub(lambda m: m["name"] + "[REDACTED]", text)
    return EMAIL.sub("[REDACTED EMAIL]", TOKEN.sub("[REDACTED TOKEN]", text))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True, type=Path)
    p.add_argument("--approval", required=True, type=Path, help="User-authored JSON with manifest_sha256, approved_paths, allow_external_roots")
    p.add_argument("--out", required=True, type=Path, help="New directory for local sanitized batches")
    a = p.parse_args()
    try:
        raw = a.manifest.read_bytes()
        manifest = json.loads(raw)
        approval = json.loads(a.approval.read_text(encoding="utf-8"))
        if approval.get("manifest_sha256") != hashlib.sha256(raw).hexdigest() or not manifest.get("selected_project"):
            raise ValueError("approval must match a selected-project manifest")
        allowed = approval.get("approved_paths")
        if not isinstance(allowed, list) or not allowed or any(not isinstance(x, str) for x in allowed) or len(set(allowed)) != len(allowed):
            raise ValueError("approved_paths must be a nonempty unique list")
        files = {e["path"]: e for e in manifest["files"]}
        if not set(allowed) <= set(files):
            raise ValueError("approval contains paths outside manifest")
        roots = [Path(x).resolve() for x in manifest["search_roots"]]
        chunks = []
        for name in allowed:
            path = Path(name)
            if not path.is_absolute() or path.is_symlink() or path.resolve() != path or not path.is_file():
                raise ValueError("invalid or symlinked approved file")
            if not any(path.is_relative_to(root) for root in roots) and approval.get("allow_external_roots") is not True:
                raise ValueError("file outside approved roots")
            st = path.stat()
            if st.st_size != files[name]["size_bytes"] or st.st_mtime_ns != files[name].get("mtime_ns") or st.st_size > 10 * 1024 * 1024:
                raise ValueError("file changed or too large; rediscover or split locally")
            # Check descriptor after opening to reduce races. No automatic upload.
            with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb") as f:
                if os.fstat(f.fileno()).st_mtime_ns != st.st_mtime_ns:
                    raise ValueError("file changed while opening")
                data = f.read(10 * 1024 * 1024 + 1)
                if len(data) != st.st_size:
                    raise ValueError("file changed while reading")
            clean = redact(data.decode("utf-8", errors="replace"))
            # Bound bytes, not character count. Full text retained in multiple chunks.
            for start in range(0, len(clean), 7000):
                chunks.append({"source_id": hashlib.sha256(name.encode()).hexdigest()[:16],
                               "part": start // 7000 + 1, "text": clean[start:start+7000]})
        a.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        for i, chunk in enumerate(chunks, 1):
            dest = a.out / f"batch-{i:04d}.json"
            # JSON escapes may add bytes, use compact UTF-8 form.
            dest.write_text(json.dumps(chunk, ensure_ascii=False), encoding="utf-8")
            dest.chmod(0o600)
        print(f"Prepared {len(chunks)} local batches; inspect and approve each before model use.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
