"""Moving selected photos into another folder."""
from __future__ import annotations

import os
import re
import shutil

from PySide6.QtCore import QThread, Signal


def unique_path(folder: str, filename: str) -> str:
    """folder/filename, or folder/name (2).ext etc. if it already exists."""
    stem, ext = os.path.splitext(filename)
    path = os.path.join(folder, filename)
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"{stem} ({n}){ext}")
        n += 1
    return path


# Covers go to the output only under their 7-digit number (ICK), e.g.
# 1234567.jpg, optionally followed by an underscore and any digits, e.g.
# 1234567_112458.jpg.
_EXPORT_STEM = re.compile(r"\d{7}(_\d+)?")


def is_export_stem(stem: str) -> bool:
    return bool(_EXPORT_STEM.fullmatch(stem))


def split_name(name: str, is_dir: bool) -> tuple[str, str]:
    """(stem, extension); a folder has no extension."""
    return (name, "") if is_dir else os.path.splitext(name)


def suggested_stem(stem: str) -> str:
    """The 7-digit number (with its _digits part) already somewhere in the name,
    else the name itself."""
    found = re.search(r"(?<!\d)\d{7}(_\d+)?(?!\d)", stem)
    return found.group(0) if found else stem


def same_folder(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class ExportWorker(QThread):
    progress = Signal(str, bool, str)  # filename, success, new_path_or_error
    finished_all = Signal()

    def __init__(self, folder: str, filenames: list[str], target: str):
        super().__init__()
        self.folder = folder
        self.filenames = filenames
        self.target = target

    def run(self) -> None:
        for filename in self.filenames:
            try:
                dest = unique_path(self.target, filename)
                # move = copy, then remove the source only after the copy succeeded
                shutil.move(os.path.join(self.folder, filename), dest)
                self.progress.emit(filename, True, dest)
            except Exception as exc:  # noqa: BLE001
                self.progress.emit(filename, False, str(exc))
        self.finished_all.emit()
