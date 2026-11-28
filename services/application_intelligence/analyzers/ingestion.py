"""
Safe Ingestion Scanner for CHAOS-INTEL (Person 1).
Performs static file inventory and safely extracts metadata without executing untrusted code.
"""

from __future__ import annotations
import os
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Set, Optional


IGNORED_DIRECTORIES: Set[str] = {
    ".git", ".svn", ".hg", "node_modules", "vendor", "__pycache__",
    ".pytest_cache", ".venv", "venv", "env", ".tox", "dist", "build",
    ".idea", ".vscode", ".next", ".nuxt", "target"
}

IGNORED_EXTENSIONS: Set[str] = {
    ".pyc", ".pyo", ".pyd", ".exe", ".dll", ".so", ".dylib", ".bin",
    ".iso", ".tar", ".gz", ".zip", ".7z", ".png", ".jpg", ".jpeg",
    ".gif", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".mp3"
}

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB per file scan limit


class FileEntry:
    def __init__(self, relative_path: str, absolute_path: Path, size_bytes: int):
        self.relative_path = relative_path
        self.absolute_path = absolute_path
        self.size_bytes = size_bytes
        self.extension = Path(relative_path).suffix.lower()

    def read_text(self, encoding: str = "utf-8", errors: str = "replace") -> str:
        """Safely read text content up to MAX_FILE_SIZE_BYTES."""
        if self.size_bytes > MAX_FILE_SIZE_BYTES:
            return ""
        try:
            with open(self.absolute_path, "r", encoding=encoding, errors=errors) as f:
                return f.read()
        except Exception:
            return ""


class IngestionScanner:
    """Scans and extracts repository file inventories safely."""

    def __init__(self, source_path: str | Path):
        self.raw_path = Path(source_path)
        self.temp_dir: Optional[str] = None
        self.root_path: Path = self._prepare_root_path()

    def _prepare_root_path(self) -> Path:
        """If source is a zip archive, extract safely into a temp directory."""
        if self.raw_path.is_file() and self.raw_path.suffix.lower() == ".zip":
            self.temp_dir = tempfile.mkdtemp(prefix="chaos_intel_scan_")
            with zipfile.ZipFile(self.raw_path, 'r') as zip_ref:
                # Prevent zip slip path traversal
                for member in zip_ref.namelist():
                    target_path = Path(self.temp_dir).joinpath(member).resolve()
                    if not str(target_path).startswith(str(Path(self.temp_dir).resolve())):
                        raise ValueError(f"Security error: Zip slip path traversal detected in {member}")
                zip_ref.extractall(self.temp_dir)
            return Path(self.temp_dir)
        elif self.raw_path.is_dir():
            return self.raw_path
        else:
            raise FileNotFoundError(f"Source path {self.raw_path} is neither a directory nor a zip file.")

    def scan(self) -> List[FileEntry]:
        """Perform directory traversal, ignoring binaries and dependency caches."""
        inventory: List[FileEntry] = []
        for root, dirs, files in os.walk(self.root_path):
            # Prune ignored directories in-place
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRECTORIES and not d.startswith(".")]

            for file_name in files:
                ext = os.path.splitext(file_name)[1].lower()
                if ext in IGNORED_EXTENSIONS:
                    continue

                abs_file = Path(root) / file_name
                try:
                    rel_file = os.path.relpath(abs_file, self.root_path).replace("\\", "/")
                    size = abs_file.stat().st_size
                    inventory.append(FileEntry(relative_path=rel_file, absolute_path=abs_file, size_bytes=size))
                except OSError:
                    continue

        return inventory

    def cleanup(self) -> None:
        """Clean up extracted temp directory if created."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            self.temp_dir = None
