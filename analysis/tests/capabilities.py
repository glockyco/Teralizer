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
