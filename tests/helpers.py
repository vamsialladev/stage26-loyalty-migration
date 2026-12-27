from __future__ import annotations

import shutil


def copy_db(source, target):
    shutil.copy(source, target)
    return target
