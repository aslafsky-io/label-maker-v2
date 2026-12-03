"""Updates from a shared network folder (DECISIONS 20).

The folder (chosen in the app's UPDATES dialog, saved in settings.json) holds:

    latest.json                    {"version": "2.2.0", "file": "IO Label Maker 2.2.0.exe",
                                    "sha256": "...", "size": 47200000, "published": "2026-12-03T10:00:00"}
    IO Label Maker 2.2.0.exe       the build itself (one file per version, so a copy in progress
                                   never meets a half-replaced file)

tools/publish_update.py puts a new build there. The app reads latest.json in the background; when it
names a newer version, UPDATE copies the file next to the running .exe, checks its size and SHA-256,
renames the running .exe to "... .exe.old" (Windows allows renaming a running program, not deleting
it), puts the new one in its place and starts it. The .old file is removed on the next start.
Only a built .exe updates itself; running from source never replaces anything.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass

APP_VERSION = "2.1.0"  # raise this for every build put in the update folder (tools/publish_update.py)
MANIFEST = "latest.json"


class UpdateError(Exception):
    """A problem worth showing as it is: no folder, unreadable manifest, bad copy..."""


@dataclass
class Update:
    version: str
    path: str      # the new .exe in the update folder
    sha256: str
    size: int


def parse_version(text):
    """"2.10.1" -> (2, 10, 1). Raises UpdateError for anything else."""
    if not isinstance(text, str) or not re.fullmatch(r"\d{1,4}(\.\d{1,4}){0,3}", text.strip()):
        raise UpdateError(f"{text!r} is not a version number like 2.1.0.")
    parts = tuple(int(p) for p in text.strip().split("."))
    return parts + (0,) * (4 - len(parts))


def is_newer(version, than=None):
    return parse_version(version) > parse_version(APP_VERSION if than is None else than)


def can_install():
    """Only the built .exe replaces itself."""
    return bool(getattr(sys, "frozen", False))


def read_manifest(folder):
    """The update folder's latest.json as an Update (whatever its version). Raises UpdateError."""
    if not folder:
        raise UpdateError("No update folder is set.")
    if not os.path.isdir(folder):
        raise UpdateError(f"Can't reach the update folder {folder}.")
    path = os.path.join(folder, MANIFEST)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise UpdateError(f"The update folder has no {MANIFEST} yet.") from None
    except (OSError, ValueError) as e:
        raise UpdateError(f"Could not read {MANIFEST}: {e}") from None
    if not isinstance(data, dict):
        raise UpdateError(f"{MANIFEST} is not in the expected form.")
    version, name, digest, size = (data.get(k) for k in ("version", "file", "sha256", "size"))
    parse_version(version)
    if (not isinstance(name, str) or os.path.basename(name) != name or not name.lower().endswith(".exe")
            or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or isinstance(size, bool) or not isinstance(size, int) or size <= 0):
        raise UpdateError(f"{MANIFEST} is not in the expected form.")
    return Update(version.strip(), os.path.join(folder, name), digest, size)


def check(folder):
    """The Update in the folder if it is newer than this build, else None. Raises UpdateError."""
    u = read_manifest(folder)
    return u if is_newer(u.version) else None


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def install(update, exe=None):
    """Put update in place of exe (the running .exe). Returns the path to start. Raises UpdateError;
    on any failure the running .exe is left (or put back) where it was."""
    exe = exe or sys.executable
    new, old = exe + ".new", exe + ".old"
    try:
        shutil.copyfile(update.path, new)
    except OSError as e:
        _remove(new)
        raise UpdateError(f"Could not copy the new version: {e}") from None
    if os.path.getsize(new) != update.size or sha256_of(new) != update.sha256:
        _remove(new)
        raise UpdateError("The copied file does not match latest.json (size or SHA-256). Nothing was changed; "
                          "the update folder may still be being written to. Try again in a minute.")
    _remove(old)  # a leftover from the last update, if it is no longer running
    try:
        os.replace(exe, old)
    except OSError as e:
        _remove(new)
        raise UpdateError(f"Could not move the running version aside: {e}") from None
    try:
        os.replace(new, exe)
    except OSError as e:
        try:
            os.replace(old, exe)
        except OSError:
            pass
        _remove(new)
        raise UpdateError(f"Could not put the new version in place: {e}") from None
    return exe


def restart(exe):
    """Start exe as a fresh, independent program (PyInstaller 6.9+: without this the new process
    would reuse this one's unpacked files, which go away when this one exits)."""
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([exe], env=env, close_fds=True, cwd=os.path.dirname(exe),
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))


def remove_old(exe=None):
    """Delete the .old file the last update left (best effort; it may still be closing)."""
    if can_install() or exe:
        _remove((exe or sys.executable) + ".old")


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass
