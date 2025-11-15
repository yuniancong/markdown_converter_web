import os
import re
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, Optional


_DISALLOWED_CHARS = {'<', '>', ':', '"', '|', '?', '*'}
_WHITESPACE_PATTERN = re.compile(r"\s+")
_DROP_CATEGORIES = {"Cc", "Cs", "Cf"}
_MAX_FILENAME_LENGTH = 200


def _sanitize_component(component: str) -> str:
    """Sanitize a filename component while preserving readable characters."""

    normalized = unicodedata.normalize('NFC', component)
    sanitized_chars = []
    separators = {os.sep}
    if os.altsep:
        separators.add(os.altsep)

    for char in normalized:
        if char in _DISALLOWED_CHARS:
            sanitized_chars.append('-')
            continue
        if char in separators:
            sanitized_chars.append('-')
            continue
        if unicodedata.category(char) in _DROP_CATEGORIES or char == '\0':
            continue
        if char.isspace():
            sanitized_chars.append(' ')
            continue
        sanitized_chars.append(char)

    sanitized = ''.join(sanitized_chars)
    sanitized = _WHITESPACE_PATTERN.sub(' ', sanitized).strip()
    sanitized = sanitized.strip('.')

    if not sanitized:
        sanitized = 'document'

    if len(sanitized) > _MAX_FILENAME_LENGTH:
        sanitized = sanitized[:_MAX_FILENAME_LENGTH].rstrip()
        sanitized = sanitized.rstrip('. ')

    return sanitized


def slugify_filename(filename: str) -> str:
    """Return a filesystem friendly filename that keeps human readable characters."""

    basename = os.path.basename(filename)
    name, dot, ext = basename.rpartition('.')
    if not dot:
        name, ext = basename, ''

    safe_name = _sanitize_component(name)
    extension = ext.lower()
    if extension:
        return f"{safe_name}.{extension}"
    return safe_name


def safe_stem_for_download(filename: str) -> str:
    """Return a sanitized filename stem suitable for download headers."""

    basename = os.path.basename(filename)
    name, dot, _ = basename.rpartition('.')
    if not dot:
        name = basename

    return _sanitize_component(name)


def ensure_path_prefix(path: Path, prefix: Path) -> None:
    """Ensure path is inside prefix to prevent directory traversal."""

    resolved_prefix = prefix.resolve()
    resolved_path = path.resolve()
    if resolved_prefix not in resolved_path.parents and resolved_path != resolved_prefix:
        raise ValueError(f"Path {resolved_path} escapes workspace {resolved_prefix}")


def patched_environment(*, extra_paths: Optional[Iterable[str]] = None) -> Dict[str, str]:
    """Return environment variables with conversion tooling directories added to PATH."""

    env = os.environ.copy()

    latex_paths = [
        "/Library/TeX/texbin",
        "/usr/local/texlive/bin",
    ]

    inferred_extras = [
        str(Path.home() / ".npm-global" / "bin"),
    ]

    if extra_paths:
        inferred_extras.extend(extra_paths)

    existing_path = env.get('PATH', '')

    ordered_paths = [path for path in latex_paths + inferred_extras if path]
    if existing_path:
        ordered_paths.append(existing_path)

    env['PATH'] = os.pathsep.join(ordered_paths)
    return env
