"""What some tests need from the host and not every host provides."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

import pytest


def _symlinks_available() -> bool:
    with tempfile.TemporaryDirectory() as directory:
        try:
            os.symlink("target", Path(directory) / "link")
        except OSError:
            return False
    return True


# A release keeps the symbolic links of the measured checkouts, so its tests
# create links. Windows refuses that to an ordinary user unless Developer Mode
# is on.
requires_symlinks = pytest.mark.skipif(
    not _symlinks_available(),
    reason="this host does not let the user create symbolic links "
    "(on Windows, turn on Developer Mode)",
)


def _file_modes_available() -> bool:
    with tempfile.TemporaryDirectory() as directory:
        file = Path(directory) / "file"
        file.touch()
        file.chmod(0o644)
        return not os.access(file, os.X_OK)


# A release keeps which files are executable. Windows file systems record no
# such permission and report every file as executable.
requires_file_modes = pytest.mark.skipif(
    not _file_modes_available(),
    reason="the file system of this host records no executable permission",
)
