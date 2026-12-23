"""Paths embedded in FFmpeg filters need two layers of escaping."""
from pathlib import Path


def filter_path(path):
    # Forward slashes keep Windows separators out of both FFmpeg parsers.
    path = Path(path).as_posix()
    option = "".join("\\" + char if char in "\\':" else char for char in path)
    return "".join("\\" + char if char in "\\'[],;" else char for char in option)
