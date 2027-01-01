"""Shared conservative citation extraction (not a full TeX interpreter)."""
import re

CITE_RE = re.compile(
    r"\\(?:cite|citep|citet|citeauthor|citeyear|autocite|parencite|textcite|nocite)\*?"
    r"(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}"
)
BIB_KEY_RE = re.compile(r"^\s*@(?:article|book|inproceedings|conference|incollection|inbook|misc|"
                        r"phdthesis|mastersthesis|techreport|unpublished|online|proceedings|manual|"
                        r"booklet|report|thesis|dataset|software)\s*[({]\s*([^,\s]+)\s*,", re.M | re.I)


def strip_comments(tex: str) -> str:
    # A percent preceded by an even number of backslashes starts a comment.
    return re.sub(r"(?<!\\)((?:\\\\)*)%[^\n]*", r"\1", tex)


def extract_cited_keys(tex: str, *, include_nocite: bool = False) -> set[str]:
    tex = strip_comments(tex)
    tex = re.sub(r"\\begin\{(?:verbatim\*?|lstlisting|minted)\}.*?\\end\{(?:verbatim\*?|lstlisting|minted)\}", "", tex, flags=re.S)
    keys = set()
    for match in CITE_RE.finditer(tex):
        if not include_nocite and match.group(0).startswith(r"\nocite"):
            continue
        keys.update(k.strip() for k in match.group(1).split(",") if k.strip())
    return keys
