#!/usr/bin/env python3
"""
ENTIU GLOBAL 4.0 — V4 Reference Collection ZIP Packager & Self-Verifier.

Packages all 60 standalone templates in ``templates/v4/ENTIU-<IND>-00{1,2,3}``
into deterministic, atomic ZIP archives under ``dist/zips/<TID>.zip`` and
performs comprehensive structural, integrity, SHA-256, local-link, secret/hygiene,
and git-ignore safety verification.

Usage:
    python tools/package_v4_zips.py
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT: Path = Path(__file__).resolve().parent.parent
V4_DIR: Path = ROOT / "templates" / "v4"
DIST_ZIPS_DIR: Path = ROOT / "dist" / "zips"

INDUSTRIES: Tuple[str, ...] = (
    "AUTO", "GASTRO", "BUILD", "HOTEL", "BEAUTY",
    "ESTATE", "PHOTO", "LAW", "CLINIC", "AGENCY",
    "PLUMB", "SOLAR", "BARBER", "VET", "FINANCE",
    "LOGISTICS", "FITNESS", "ACADEMY", "BAKERY", "EVENTS",
)
CONCEPTS: Tuple[str, ...] = ("001", "002", "003")
EXPECTED_TIDS: Tuple[str, ...] = tuple(
    f"ENTIU-{ind}-{con}" for ind in INDUSTRIES for con in CONCEPTS
)

EXCLUDED_PAGES: Set[str] = {
    "404.html", "login.html", "register.html", "signup.html",
    "terms.html", "privacy.html", "cookies.html", "refunds.html",
    "license.html", "company.html", "legal.html",
}

MANIFEST_REQUIRED_KEYS: Set[str] = {
    "template_id", "version", "industry", "creative_direction",
    "pages", "unique_images", "demo_brand",
}

TEMPLATE_I18N_SCRIPT_RX: re.Pattern[str] = re.compile(
    r"""\s*<script\b[^>]*\bsrc\s*=\s*["'][^"']*template-i18n\.js[^"']*["'][^>]*>\s*</script>""",
    re.I,
)

SEMVER_REGEX: re.Pattern[str] = re.compile(r"^\d+\.\d+\.\d+$")

# M4 runs entiu_quality_gate.py concurrently and writes screenshots/ inside templates/v4/*.
# Always prune these directories by entry name BEFORE stat() or descent.
PRUNE_DIR_NAMES: Set[str] = {
    "screenshots", "__pycache__", ".git", ".hg", ".svn",
    ".vscode", ".idea", "node_modules",
}

JUNK_FILE_NAMES: Set[str] = {
    ".ds_store", "thumbs.db", "desktop.ini",
}

JUNK_SUFFIXES: Tuple[str, ...] = (
    ".pyc", ".pyo", ".tmp", ".bak", ".swp", "~",
)

ALLOWED_ASSET_EXTS: Set[str] = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg",
    ".woff", ".woff2", ".ttf", ".otf", ".eot", ".css", ".js",
}

BINARY_ZIP_EXTS: Set[str] = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".bmp", ".tiff",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp4", ".webm", ".mp3", ".wav", ".ogg",
    ".pdf", ".zip", ".gz", ".tar", ".7z", ".exe", ".dll", ".so", ".pyc",
}

MIN_ZIP_BYTES: int = 5120
DETERMINISTIC_ZIP_TIME: Tuple[int, int, int, int, int, int] = (2026, 1, 1, 0, 0, 0)

ATTR_REF_REGEX: re.Pattern[str] = re.compile(
    r"""(?<![\w-])(?:href|data-src|src|poster)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.I,
)
SRCSET_REGEX: re.Pattern[str] = re.compile(
    r"""(?<![\w-])srcset\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.I,
)
CSS_URL_REGEX: re.Pattern[str] = re.compile(
    r"""url\(\s*([^)]+?)\s*\)""",
    re.I,
)
SCRIPT_BODY_REGEX: re.Pattern[str] = re.compile(
    r"""(<script\b[^>]*>).*?(</script>)""",
    re.I | re.S,
)

# Secret & prohibited string patterns constructed dynamically so this script
# never self-matches repo-wide secret scans.
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "stripe_key",
        re.compile(r"\b(?:sk|rk)" + r"_(?:live|test)" + r"_[0-9A-Za-z]{16,}"),
    ),
    (
        "stripe_wh",
        re.compile(r"\bwh" + r"sec_[0-9A-Za-z]{16,}"),
    ),
    (
        "aws_key",
        re.compile(r"\bAK" + r"IA[0-9A-Z]{16}\b"),
    ),
    (
        "gcp_key",
        re.compile(r"\bAI" + r"za[0-9A-Za-z\-_]{35}\b"),
    ),
    (
        "gh_token",
        re.compile(
            r"\b(?:gh[pou]" + r"_[A-Za-z0-9]{30,}|github_" + r"pat_[A-Za-z0-9_]{20,})\b"
        ),
    ),
    (
        "slack_token",
        re.compile(r"\bxox" + r"[baprs]-[0-9A-Za-z\-]{10,}\b"),
    ),
    (
        "private_key_block",
        re.compile(
            "-" * 5 + "BEGIN" + r"\s+(?:RSA |EC |DSA |OPENSSH )?" + "PRIVATE " + "KEY" + "-" * 5
        ),
    ),
    (
        "env_stripe_secret",
        re.compile(
            "(?:STRIPE_SECRET" + "_KEY|STRIPE_WEBHOOK" + r"_SECRET)\s*=\s*['\"]?[^\s'\"]{8,}"
        ),
    ),
]

PROHIBITED_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("localweb", re.compile(r"\bLocal" + r"Web\b", re.I)),
    ("legacy_email", re.compile(r"agentaiuk90" + r"@gmail\.com", re.I)),
    ("lorem_ipsum", re.compile(r"\bLorem\s+Ipsum\b", re.I)),
    ("aggregate_rating", re.compile(r"Aggregate" + r"Rating", re.I)),
    ("template_placeholder", re.compile(r"\{\{[^}]+\}\}|\[PENDING[^\]]*\]", re.I)),
]


@dataclass
class TemplatePackagePlan:
    tid: str
    template_dir: Path
    files: List[Tuple[str, Path]] = field(default_factory=list)
    manifest_pages: List[str] = field(default_factory=list)
    disk_asset_sha256: Dict[str, str] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


@dataclass
class TemplateResult:
    tid: str
    zip_path: Path
    zip_bytes: int = 0
    file_count: int = 0
    asset_count: int = 0
    ok: bool = False
    errors: List[str] = field(default_factory=list)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def is_junk_filename(name: str) -> bool:
    low = name.lower()
    if low in JUNK_FILE_NAMES:
        return True
    if low.startswith(".env"):
        return True
    if any(low.endswith(sfx) for sfx in JUNK_SUFFIXES):
        return True
    return False


def discover_template_dirs(v4_dir: Path, filter_tids: Optional[Sequence[str]] = None) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    if not v4_dir.is_dir():
        return [], [f"Missing templates directory: {v4_dir}"]

    present_dirs: Set[str] = set()
    with os.scandir(v4_dir) as it:
        for entry in it:
            if entry.name in PRUNE_DIR_NAMES or entry.name.lower() in PRUNE_DIR_NAMES:
                continue
            if entry.is_symlink():
                errors.append(f"Unexpected symlink inside {v4_dir}: {entry.name}")
                continue
            if entry.is_dir(follow_symlinks=False):
                present_dirs.add(entry.name)

    if filter_tids:
        target_tids = list(dict.fromkeys(filter_tids))
        missing = [tid for tid in target_tids if tid not in present_dirs]
        if missing:
            errors.append(f"Requested template(s) not found on disk: {missing}")
        return [tid for tid in target_tids if tid in present_dirs], errors

    missing_expected = [tid for tid in EXPECTED_TIDS if tid not in present_dirs]
    unexpected = sorted(present_dirs - set(EXPECTED_TIDS))
    if missing_expected:
        errors.append(f"Missing expected templates ({len(missing_expected)}): {missing_expected}")
    if unexpected:
        errors.append(f"Unexpected template directories in templates/v4/: {unexpected}")

    discovered = [tid for tid in EXPECTED_TIDS if tid in present_dirs]
    return discovered, errors


def collect_and_validate_template(tid: str, tdir: Path, localized: bool = False) -> TemplatePackagePlan:
    plan = TemplatePackagePlan(tid=tid, template_dir=tdir)
    is_concept_001 = tid.endswith("-001")

    root_html_map: Dict[str, Path] = {}
    manifest_path: Optional[Path] = None
    readme_path: Optional[Path] = None
    license_path: Optional[Path] = None
    attributions_path: Optional[Path] = None
    assets_dir: Optional[Path] = None

    # Top-level traversal using os.scandir: prune excluded dirs BEFORE stat/descent.
    try:
        with os.scandir(tdir) as it:
            entries = sorted(it, key=lambda e: e.name)
    except OSError as exc:
        plan.errors.append(f"{tid}: failed to scan directory: {exc}")
        return plan

    for entry in entries:
        name = entry.name
        low = name.lower()

        if low in PRUNE_DIR_NAMES:
            continue
        if entry.is_symlink():
            plan.errors.append(f"{tid}: symlink not allowed: {name}")
            continue
        if low.startswith(".env"):
            plan.errors.append(f"{tid}: forbidden .env file on disk: {name}")
            continue
        if is_junk_filename(name):
            continue

        if entry.is_dir(follow_symlinks=False):
            if name == "assets":
                assets_dir = Path(entry.path)
            else:
                plan.errors.append(f"{tid}: unexpected directory in template root: {name}")
            continue

        if not entry.is_file(follow_symlinks=False):
            continue

        fpath = Path(entry.path)
        try:
            fsize = entry.stat(follow_symlinks=False).st_size
        except OSError as exc:
            plan.errors.append(f"{tid}: stat failed for {name}: {exc}")
            continue

        if fsize == 0:
            plan.errors.append(f"{tid}: 0-byte file rejected: {name}")
            continue

        if name == "manifest.json":
            manifest_path = fpath
        elif name == "README.md":
            readme_path = fpath
        elif name == "LICENSE.txt":
            license_path = fpath
        elif name == "ATTRIBUTIONS.md":
            attributions_path = fpath
        elif low.endswith(".html"):
            if low in EXCLUDED_PAGES:
                plan.errors.append(f"{tid}: excluded page file present: {name}")
            else:
                root_html_map[name] = fpath
        else:
            plan.errors.append(f"{tid}: unexpected root file: {name}")

    # Validate manifest.json
    if manifest_path is None:
        plan.errors.append(f"{tid}: missing manifest.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            plan.errors.append(f"{tid}: invalid manifest.json: {exc}")
            manifest = None

        if isinstance(manifest, dict):
            keys = set(manifest.keys())
            allowed_keys = MANIFEST_REQUIRED_KEYS | ({"localization"} if localized else set())
            if not MANIFEST_REQUIRED_KEYS.issubset(keys) or not keys.issubset(allowed_keys):
                plan.errors.append(
                    f"{tid}: manifest.json keys mismatch: got {sorted(keys)}, expected {sorted(allowed_keys)}"
                )
            if manifest.get("template_id") != tid:
                plan.errors.append(f"{tid}: manifest template_id={manifest.get('template_id')!r} != {tid!r}")
            if not SEMVER_REGEX.match(str(manifest.get("version", ""))):
                plan.errors.append(f"{tid}: invalid manifest version={manifest.get('version')!r}")
            if not str(manifest.get("industry", "")).strip():
                plan.errors.append(f"{tid}: empty manifest industry")
            if len(str(manifest.get("creative_direction", "")).strip()) < 3:
                plan.errors.append(f"{tid}: invalid manifest creative_direction")
            if manifest.get("unique_images") != 8:
                plan.errors.append(f"{tid}: manifest unique_images={manifest.get('unique_images')!r} != 8")
            if "(Sample)" not in str(manifest.get("demo_brand", "")):
                plan.errors.append(f"{tid}: manifest demo_brand missing '(Sample)'")

            pages = manifest.get("pages")
            if not isinstance(pages, list) or not all(isinstance(p, str) for p in pages):
                plan.errors.append(f"{tid}: manifest pages must be a list of strings")
            else:
                if len(set(pages)) != len(pages):
                    plan.errors.append(f"{tid}: manifest pages contains duplicates")
                if "index.html" not in pages:
                    plan.errors.append(f"{tid}: manifest pages missing index.html")
                if len(pages) < 6:
                    plan.errors.append(f"{tid}: manifest pages has {len(pages)} < 6 pages")
                for p in pages:
                    if p.lower() in EXCLUDED_PAGES:
                        plan.errors.append(f"{tid}: manifest lists excluded page: {p}")
                if sorted(pages) != sorted(root_html_map.keys()):
                    plan.errors.append(
                        f"{tid}: manifest pages {sorted(pages)} != disk HTMLs {sorted(root_html_map.keys())}"
                    )
                plan.manifest_pages = sorted(pages)
        elif manifest is not None:
            plan.errors.append(f"{tid}: manifest.json root must be JSON object")

    # Validate README.md
    if readme_path is None:
        plan.errors.append(f"{tid}: missing README.md")
    else:
        readme_text = readme_path.read_text(encoding="utf-8", errors="replace")
        readme_stripped = readme_text.strip()
        min_len = 50 if is_concept_001 else 150
        if len(readme_stripped) < min_len:
            plan.errors.append(f"{tid}: README.md too short ({len(readme_stripped)} < {min_len} chars)")
        readme_low = readme_text.lower()
        if tid.lower() not in readme_low:
            plan.errors.append(f"{tid}: README.md missing template ID {tid}")
        if not is_concept_001 and not localized:
            if not any(k in readme_low for k in ("install", "deploy", "host")):
                plan.errors.append(f"{tid}: README.md missing install/deploy section")
            if not any(k in readme_low for k in ("customiz", "customis", "palette", "font", "color", "colour")):
                plan.errors.append(f"{tid}: README.md missing customization section")
            if not any(k in readme_low for k in ("licen", "attribut", "cc", "wikimedia", "public domain")):
                plan.errors.append(f"{tid}: README.md missing license/attribution section")
            if not any(k in readme_low for k in ("form", "backend", "formsubmit", "email")):
                plan.errors.append(f"{tid}: README.md missing form setup section")

    # Validate root HTMLs
    if "index.html" not in root_html_map:
        plan.errors.append(f"{tid}: missing root index.html")
    if len(root_html_map) < 6:
        plan.errors.append(f"{tid}: found {len(root_html_map)} < 6 business HTML files")

    # Collect assets/ (required >=8 for -002/-003, optional/absent for -001)
    asset_files: List[Tuple[str, Path]] = []
    if assets_dir is not None:
        for dirpath, dirnames, filenames in os.walk(assets_dir, topdown=True, followlinks=False):
            # Prune excluded dirs in-place before descent
            dirnames[:] = sorted(
                d for d in dirnames if d.lower() not in PRUNE_DIR_NAMES
            )
            cur_dir = Path(dirpath)
            for fname in sorted(filenames):
                if fname.lower().startswith(".env"):
                    plan.errors.append(f"{tid}: forbidden .env file in assets: {fname}")
                    continue
                if is_junk_filename(fname):
                    continue
                fpath = cur_dir / fname
                if fpath.is_symlink():
                    plan.errors.append(f"{tid}: symlink not allowed in assets: {fname}")
                    continue
                try:
                    fsize = fpath.stat().st_size
                except OSError as exc:
                    plan.errors.append(f"{tid}: stat failed for asset {fname}: {exc}")
                    continue
                if fsize == 0:
                    plan.errors.append(f"{tid}: 0-byte asset file rejected: {fname}")
                    continue
                if fpath.suffix.lower() not in ALLOWED_ASSET_EXTS:
                    plan.errors.append(f"{tid}: disallowed asset file extension: {fname}")
                    continue
                rel_posix = fpath.relative_to(tdir).as_posix()
                if "\\" in rel_posix or rel_posix.startswith("/") or ".." in PurePosixPath(rel_posix).parts:
                    plan.errors.append(f"{tid}: unsafe asset relative path: {rel_posix}")
                    continue
                asset_files.append((rel_posix, fpath))
                plan.disk_asset_sha256[rel_posix] = sha256_file(fpath)

    if not is_concept_001 and len(asset_files) < 8:
        plan.errors.append(f"{tid}: expected >= 8 local assets for -002/-003, found {len(asset_files)}")

    # Validate LICENSE.txt and ATTRIBUTIONS.md
    if license_path is None:
        plan.errors.append(f"{tid}: missing LICENSE.txt")
    if attributions_path is None:
        plan.errors.append(f"{tid}: missing ATTRIBUTIONS.md")

    # Build deterministic sorted file list for archive
    packaged: List[Tuple[str, Path]] = []
    for html_name in sorted(root_html_map.keys()):
        packaged.append((html_name, root_html_map[html_name]))
    if manifest_path is not None:
        packaged.append(("manifest.json", manifest_path))
    if readme_path is not None:
        packaged.append(("README.md", readme_path))
    if license_path is not None:
        packaged.append(("LICENSE.txt", license_path))
    if attributions_path is not None:
        packaged.append(("ATTRIBUTIONS.md", attributions_path))
    packaged.extend(sorted(asset_files, key=lambda item: item[0]))

    # Final path sanity check before archiving
    seen_arc: Set[str] = set()
    for arcname, _ in packaged:
        if (
            not arcname
            or "\\" in arcname
            or arcname.startswith("/")
            or ".." in PurePosixPath(arcname).parts
            or arcname in seen_arc
        ):
            plan.errors.append(f"{tid}: invalid archive entry name: {arcname!r}")
        seen_arc.add(arcname)

    plan.files = packaged
    return plan


def strip_template_i18n_script(html_text: str) -> str:
    return TEMPLATE_I18N_SCRIPT_RX.sub("", html_text)


def write_zip_atomic(plan: TemplatePackagePlan, dest_zip: Path, strip_i18n: bool = True) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = dest_zip.parent / f".{dest_zip.name}.tmp.{os.getpid()}"
    try:
        with zipfile.ZipFile(
            tmp_zip,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as zf:
            for arcname, src_path in plan.files:
                payload = src_path.read_bytes()
                if strip_i18n and arcname.lower().endswith(".html"):
                    html_txt = strip_template_i18n_script(payload.decode("utf-8", errors="replace"))
                    payload = html_txt.encode("utf-8")
                zi = zipfile.ZipInfo(filename=arcname, date_time=DETERMINISTIC_ZIP_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                zf.writestr(zi, payload)
        os.replace(tmp_zip, dest_zip)
    finally:
        if tmp_zip.exists():
            try:
                tmp_zip.unlink()
            except OSError:
                pass


def normalize_local_ref(raw_ref: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Returns (normalized_posix_target, error_reason).
    Returns (None, None) when the reference is external/anchor/query-only/empty.
    """
    ref = raw_ref.strip()
    if not ref or ref.startswith(("#", "?")):
        return None, None
    low = ref.lower()
    if low.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//")):
        return None, None

    # Strip #fragment first, then ?query
    target = ref.split("#", 1)[0].split("?", 1)[0].strip()
    if not target:
        return None, None
    if "\\" in target:
        return None, f"backslash in local ref {raw_ref!r}"
    if target.startswith("/"):
        return None, f"leading slash in local ref {raw_ref!r}"
    while target.startswith("./"):
        target = target[2:]
    if not target:
        return None, f"empty normalized target for {raw_ref!r}"
    if ".." in PurePosixPath(target).parts:
        return None, f"parent traversal '..' in local ref {raw_ref!r}"
    return target, None


def extract_html_local_refs(html_text: str) -> List[str]:
    # Strip inline JS bodies (preserving <script src="..."> attributes) to avoid
    # false positives on JS string concatenation such as '<a href="' + url + '">'.
    markup_only = SCRIPT_BODY_REGEX.sub(r"\1\2", html_text)
    refs: List[str] = []
    for m in ATTR_REF_REGEX.finditer(markup_only):
        val = m.group(1) if m.group(1) is not None else m.group(2)
        if val is not None:
            refs.append(val)
    for m in SRCSET_REGEX.finditer(markup_only):
        val = m.group(1) if m.group(1) is not None else m.group(2)
        if val:
            for item in val.split(","):
                tok = item.strip().split()
                if tok:
                    refs.append(tok[0])
    for m in CSS_URL_REGEX.finditer(markup_only):
        inner = m.group(1).strip()
        if len(inner) >= 2 and inner[0] == inner[-1] and inner[0] in ("'", '"'):
            inner = inner[1:-1].strip()
        refs.append(inner)
    return refs


def scan_text_payload(label: str, text: str) -> List[str]:
    hits: List[str] = []
    for pname, prx in SECRET_PATTERNS:
        if prx.search(text):
            hits.append(f"{label}:secret:{pname}")
    for pname, prx in PROHIBITED_PATTERNS:
        if prx.search(text):
            hits.append(f"{label}:prohibited:{pname}")
    return hits


def verify_zip_archive(
    tid: str,
    zip_path: Path,
    disk_asset_sha256: Optional[Dict[str, str]] = None,
    expected_locale: Optional[str] = None,
) -> TemplateResult:
    res = TemplateResult(tid=tid, zip_path=zip_path)
    is_concept_001 = tid.endswith("-001")
    is_localized = expected_locale is not None

    if not zip_path.is_file():
        res.errors.append(f"{tid}: missing ZIP file {zip_path}")
        return res

    res.zip_bytes = zip_path.stat().st_size
    if res.zip_bytes < MIN_ZIP_BYTES:
        res.errors.append(f"{tid}: ZIP size {res.zip_bytes} < {MIN_ZIP_BYTES} bytes")

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad_crc = zf.testzip()
            if bad_crc is not None:
                res.errors.append(f"{tid}: CRC testzip() failed at {bad_crc}")

            infos = zf.infolist()
            res.file_count = sum(1 for zi in infos if not zi.is_dir())
            names = [zi.filename for zi in infos]
            name_set = set(names)

            root_htmls: List[str] = []
            has_manifest = False
            has_readme = False
            has_license = False
            has_attributions = False
            manifest_pages: Optional[List[str]] = None
            zip_asset_sha256: Dict[str, str] = {}

            loc_meta: Optional[dict] = None
            for zi in infos:
                fn = zi.filename
                low = fn.lower()

                if fn.startswith("/") or ".." in PurePosixPath(fn).parts or "\\" in fn:
                    res.errors.append(f"{tid}: unsafe ZIP path: {fn}")
                if (
                    "screenshots/" in low
                    or low.endswith("desktop_1440.png")
                    or low.endswith("mobile_375.png")
                ):
                    res.errors.append(f"{tid}: screenshot leaked into ZIP: {fn}")
                if (
                    any(j in low for j in ("__pycache__", ".git/", ".ds_store", "thumbs.db", "desktop.ini"))
                    or PurePosixPath(fn).name.lower().startswith(".env")
                    or low.endswith((".pyc", ".pyo", ".tmp"))
                ):
                    res.errors.append(f"{tid}: junk entry in ZIP: {fn}")

                if zi.is_dir():
                    continue

                if zi.file_size == 0:
                    res.errors.append(f"{tid}: 0-byte entry in ZIP: {fn}")

                if "/" not in fn and low.endswith(".html") and low not in EXCLUDED_PAGES:
                    root_htmls.append(fn)
                elif "/" not in fn and low.endswith(".html"):
                    res.errors.append(f"{tid}: excluded HTML page inside ZIP: {fn}")
                elif fn == "manifest.json":
                    has_manifest = True
                elif fn == "README.md":
                    has_readme = True
                elif fn == "LICENSE.txt":
                    has_license = True
                elif fn == "ATTRIBUTIONS.md":
                    has_attributions = True
                elif fn.startswith("assets/"):
                    pass
                else:
                    res.errors.append(f"{tid}: unexpected archive entry: {fn}")

                raw_bytes = zf.read(fn)
                if fn.startswith("assets/"):
                    zip_asset_sha256[fn] = sha256_bytes(raw_bytes)

                ext = PurePosixPath(fn).suffix.lower()
                if ext not in BINARY_ZIP_EXTS and b"\x00" not in raw_bytes:
                    text = raw_bytes.decode("utf-8", errors="ignore")
                    res.errors.extend(scan_text_payload(f"{tid}.zip/{fn}", text))

                    if fn == "manifest.json":
                        try:
                            manifest = json.loads(text)
                            allowed_keys = MANIFEST_REQUIRED_KEYS | ({"localization"} if is_localized else set())
                            keys_ok = (
                                isinstance(manifest, dict)
                                and MANIFEST_REQUIRED_KEYS.issubset(manifest.keys())
                                and set(manifest.keys()).issubset(allowed_keys)
                            )
                            if (
                                not keys_ok
                                or manifest.get("template_id") != tid
                                or manifest.get("unique_images") != 8
                                or "(Sample)" not in str(manifest.get("demo_brand", ""))
                            ):
                                res.errors.append(f"{tid}: manifest.json inside ZIP failed schema/metadata check")
                            else:
                                if is_localized:
                                    loc_meta = manifest.get("localization")
                                    if (
                                        not isinstance(loc_meta, dict)
                                        or loc_meta.get("base_template_id") != tid
                                        or loc_meta.get("locale") != expected_locale
                                        or loc_meta.get("counts_as_new_layout") is not False
                                    ):
                                        res.errors.append(f"{tid}: localized manifest.json missing/invalid localization metadata")
                                if isinstance(manifest.get("pages"), list):
                                    manifest_pages = sorted(str(p) for p in manifest["pages"])
                        except Exception as exc:
                            res.errors.append(f"{tid}: manifest.json inside ZIP invalid JSON: {exc}")

            if not has_manifest:
                res.errors.append(f"{tid}: missing root manifest.json in ZIP")
            if not has_readme:
                res.errors.append(f"{tid}: missing root README.md in ZIP")
            if not has_license:
                res.errors.append(f"{tid}: missing root LICENSE.txt in ZIP")
            if not has_attributions:
                res.errors.append(f"{tid}: missing root ATTRIBUTIONS.md in ZIP")
            if "index.html" not in root_htmls:
                res.errors.append(f"{tid}: missing root index.html in ZIP")
            if len(root_htmls) < 6:
                res.errors.append(f"{tid}: only {len(root_htmls)} < 6 business HTMLs in ZIP")
            if manifest_pages is not None and sorted(root_htmls) != manifest_pages:
                res.errors.append(f"{tid}: ZIP HTMLs {sorted(root_htmls)} != manifest pages {manifest_pages}")

            res.asset_count = len(zip_asset_sha256)
            if not is_concept_001:
                if res.asset_count < 8:
                    res.errors.append(f"{tid}: ZIP has {res.asset_count} < 8 assets/")
                if disk_asset_sha256 is not None and zip_asset_sha256 != disk_asset_sha256:
                    res.errors.append(f"{tid}: ZIP assets SHA-256 mismatch vs disk")

            # Verify local references inside every HTML in ZIP
            for rhtml in sorted(root_htmls):
                htext = zf.read(rhtml).decode("utf-8", errors="ignore")
                if "template-i18n.js" in htext or "../../../" in htext:
                    res.errors.append(f"{tid}: {rhtml}: residual external template-i18n.js / ../../../ reference in ZIP")
                if is_localized and isinstance(loc_meta, dict):
                    bcp47 = str(loc_meta.get("bcp47", ""))
                    expected_dir = str(loc_meta.get("dir", "ltr"))
                    if bcp47 and f'lang="{bcp47}"' not in htext:
                        res.errors.append(f"{tid}: {rhtml}: missing lang=\"{bcp47}\"")
                    if f'dir="{expected_dir}"' not in htext:
                        res.errors.append(f"{tid}: {rhtml}: missing dir=\"{expected_dir}\"")
                    if expected_dir == "rtl" and 'data-entiu-rtl="true"' not in htext:
                        res.errors.append(f"{tid}: {rhtml}: missing RTL style rules")
                for raw_ref in extract_html_local_refs(htext):
                    target, ref_err = normalize_local_ref(raw_ref)
                    if ref_err:
                        res.errors.append(f"{tid}: {rhtml}: {ref_err}")
                    elif target is not None and target not in name_set:
                        res.errors.append(f"{tid}: {rhtml}: broken local ref {raw_ref!r} -> {target!r}")
    except Exception as exc:
        res.errors.append(f"{tid}: failed opening/verifying ZIP: {exc}")

    res.ok = len(res.errors) == 0
    return res


def _is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes.wintypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        ERROR_ACCESS_DENIED = 5
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [ctypes.wintypes.DWORD, ctypes.wintypes.BOOL, ctypes.wintypes.DWORD]
        kernel32.OpenProcess.restype = ctypes.wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [ctypes.wintypes.HANDLE, ctypes.POINTER(ctypes.wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = ctypes.wintypes.BOOL
        kernel32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
        kernel32.CloseHandle.restype = ctypes.wintypes.BOOL

        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            err = ctypes.get_last_error()
            return err == ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.wintypes.DWORD()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return exit_code.value == STILL_ACTIVE
            return True
        finally:
            kernel32.CloseHandle(handle)
    else:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return False
        return True


def cleanup_stale_zips(dist_zips_dir: Path, expected_filenames: Set[str]) -> List[str]:
    removed: List[str] = []
    if not dist_zips_dir.is_dir():
        return removed
    now = time.time()
    with os.scandir(dist_zips_dir) as it:
        for entry in it:
            if not entry.is_file(follow_symlinks=False):
                continue
            name = entry.name
            if name in expected_filenames:
                continue
            low = name.lower()
            if low.endswith(".zip"):
                Path(entry.path).unlink()
                removed.append(name)
            elif ".zip.tmp." in low:
                idx = low.rfind(".zip.tmp.")
                suffix = name[idx + len(".zip.tmp.") :]
                pid = int(suffix) if suffix.isdigit() else None
                if pid is not None and _is_pid_alive(pid):
                    continue
                try:
                    age_seconds = now - entry.stat(follow_symlinks=False).st_mtime
                except OSError:
                    continue
                if age_seconds < 300.0:
                    continue
                Path(entry.path).unlink()
                removed.append(name)
    return sorted(removed)


def run_git(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def verify_git_safety() -> List[str]:
    errors: List[str] = []

    branch_cp = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    if branch_cp.returncode != 0:
        errors.append(f"git rev-parse failed: {branch_cp.stderr.strip()}")
    else:
        branch = branch_cp.stdout.strip()
        if not branch:
            errors.append("git rev-parse returned empty branch name")

    for probe in ("dist/", "dist/zips/ENTIU-AUTO-001.zip", "__pycache__/x.pyc"):
        cp = run_git(["check-ignore", "-q", probe])
        if cp.returncode != 0:
            errors.append(f"git check-ignore failed for {probe!r} (check .gitignore)")

    ls_dist = run_git(["ls-files", "dist/"])
    if ls_dist.returncode != 0 or ls_dist.stdout.strip():
        errors.append(f"git ls-files dist/ must be empty, got: {ls_dist.stdout.strip()!r}")

    ls_zips = run_git(["ls-files", "*.zip"])
    if ls_zips.returncode != 0 or ls_zips.stdout.strip():
        errors.append(f"git ls-files '*.zip' must be empty, got: {ls_zips.stdout.strip()!r}")

    return errors


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Package and verify ENTIU GLOBAL 4.2 v4 templates into dist/zips/<TID>.zip or dist/zips/<locale>/<TID>.zip"
    )
    parser.add_argument(
        "--tid",
        action="append",
        dest="tids",
        help="Optional template ID(s) to package/verify (default: all 60 templates)",
    )
    parser.add_argument(
        "--locale",
        action="append",
        dest="locales",
        help="Optional target locale(s) for standalone localized ZIPs in dist/zips/<locale>/<TID>.zip",
    )
    parser.add_argument(
        "--all-locales",
        action="store_true",
        help="Package/verify standalone localized ZIPs for all 34 canonical locales",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify existing ZIPs in dist/zips/ without rebuilding",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print per-template summary lines",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON summary",
    )
    return parser.parse_args(argv)


def _load_localize_module():
    import importlib.util

    loc_path = Path(__file__).resolve().parent / "localize_template.py"
    spec = importlib.util.spec_from_file_location("entiu_localize_template", str(loc_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {loc_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def main(argv: Optional[Sequence[str]] = None) -> int:
    import shutil

    args = parse_args(argv)
    tids, discovery_errors = discover_template_dirs(V4_DIR, args.tids)

    results: List[TemplateResult] = []
    overall_errors: List[str] = list(discovery_errors)

    target_locales: List[Optional[str]] = []
    loc_mod = None
    if args.all_locales or args.locales:
        loc_mod = _load_localize_module()
        if args.all_locales:
            target_locales = list(loc_mod.ALL_34_CANONICAL)
        else:
            seen_locs: List[str] = []
            for raw_loc in args.locales:
                c = loc_mod.normalize_locale_code(raw_loc)
                if c not in seen_locs:
                    seen_locs.append(c)
            target_locales = seen_locs
    else:
        target_locales = [None]

    if not args.verify_only and not args.tids:
        for loc in target_locales:
            out_dir = DIST_ZIPS_DIR if loc is None else (DIST_ZIPS_DIR / loc)
            removed = cleanup_stale_zips(out_dir, {f"{tid}.zip" for tid in EXPECTED_TIDS})
            if removed and args.verbose and not args.json:
                print(f"[CLEAN] Removed stale archives in {out_dir.relative_to(ROOT).as_posix()}: {removed}")

    stage_root = ROOT / "dist" / ".stage_localize"
    try:
        for loc in target_locales:
            out_dir = DIST_ZIPS_DIR if loc is None else (DIST_ZIPS_DIR / loc)
            for tid in tids:
                tdir = V4_DIR / tid
                dest_zip = out_dir / f"{tid}.zip"

                if loc is None:
                    plan = collect_and_validate_template(tid, tdir, localized=False)
                    if plan.errors:
                        overall_errors.extend(plan.errors)
                        results.append(
                            TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=list(plan.errors))
                        )
                        continue
                    if not args.verify_only:
                        try:
                            write_zip_atomic(plan, dest_zip, strip_i18n=True)
                        except Exception as exc:
                            err = f"{tid}: failed writing ZIP {dest_zip}: {exc}"
                            overall_errors.append(err)
                            results.append(TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=[err]))
                            continue
                    v_res = verify_zip_archive(tid, dest_zip, disk_asset_sha256=plan.disk_asset_sha256, expected_locale=None)
                    results.append(v_res)
                    if not v_res.ok:
                        overall_errors.extend(v_res.errors)
                else:
                    src_plan = collect_and_validate_template(tid, tdir, localized=False)
                    if src_plan.errors:
                        overall_errors.extend(src_plan.errors)
                        results.append(
                            TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=list(src_plan.errors))
                        )
                        continue
                    if not args.verify_only:
                        stage_dir = stage_root / f"{loc}_{tid}_{os.getpid()}"
                        try:
                            ok_loc, loc_summary = loc_mod.localize_template(tid, loc, stage_dir)
                            if not ok_loc:
                                errs = [f"{tid}[{loc}]: {e}" for e in loc_summary.get("errors", [])]
                                overall_errors.extend(errs)
                                results.append(TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=errs))
                                continue
                            loc_plan = collect_and_validate_template(tid, stage_dir, localized=True)
                            if loc_plan.errors:
                                overall_errors.extend(loc_plan.errors)
                                results.append(TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=list(loc_plan.errors)))
                                continue
                            write_zip_atomic(loc_plan, dest_zip, strip_i18n=True)
                        except Exception as exc:
                            err = f"{tid}[{loc}]: failed building localized ZIP {dest_zip}: {exc}"
                            overall_errors.append(err)
                            results.append(TemplateResult(tid=tid, zip_path=dest_zip, ok=False, errors=[err]))
                            continue
                        finally:
                            shutil.rmtree(stage_dir, ignore_errors=True)
                    v_res = verify_zip_archive(
                        tid,
                        dest_zip,
                        disk_asset_sha256=src_plan.disk_asset_sha256,
                        expected_locale=loc,
                    )
                    results.append(v_res)
                    if not v_res.ok:
                        overall_errors.extend(v_res.errors)
    finally:
        # Only remove empty stage_root so concurrent packagers never delete another PID's active stage_dir
        if stage_root.exists():
            try:
                stage_root.rmdir()
            except OSError:
                pass

    git_errors = verify_git_safety()
    overall_errors.extend(git_errors)

    expected_total = len(EXPECTED_TIDS) * len(target_locales)
    if not args.tids and len(results) != expected_total:
        overall_errors.append(f"Expected {expected_total} packaged templates, processed {len(results)}")

    passed = sum(1 for r in results if r.ok)
    total = len(results)
    success = len(overall_errors) == 0 and passed == total and (bool(args.tids) or total == expected_total)

    if args.json:
        payload = {
            "success": success,
            "passed": passed,
            "total": total,
            "locales": [l or "en" for l in target_locales],
            "git_errors": git_errors,
            "errors": overall_errors,
            "zips": [
                {
                    "tid": r.tid,
                    "zip_path": str(r.zip_path),
                    "zip_bytes": r.zip_bytes,
                    "file_count": r.file_count,
                    "asset_count": r.asset_count,
                    "ok": r.ok,
                    "errors": r.errors,
                }
                for r in results
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        if args.verbose:
            for r in results:
                status = "PASS" if r.ok else "FAIL"
                print(
                    f"[{status}] {r.tid}: {r.zip_bytes:,} B | "
                    f"{r.file_count} files ({r.asset_count} assets) -> {r.zip_path.relative_to(ROOT).as_posix()}"
                )
        if overall_errors:
            for err in overall_errors:
                print(f"[ERROR] {err}", file=sys.stderr)
        print(
            f"[SUMMARY] {'PASS' if success else 'FAIL'}: "
            f"{passed}/{total} templates verified in {DIST_ZIPS_DIR.relative_to(ROOT).as_posix()}"
        )

    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
