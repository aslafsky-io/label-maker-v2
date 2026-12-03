"""Put the built .exe in the shared update folder (DECISIONS 20).

Run from the project root, after raising updater.APP_VERSION and rebuilding:

    .venv\\Scripts\\python tools\\publish_update.py "\\\\server\\share\\IO Label Maker"

Copies dist\\IO Label Maker.exe to "IO Label Maker <version>.exe" in that folder, checks the copy,
then writes latest.json (last, and in one step, so the label makers never see a manifest that
points at a half-copied file). Refuses a version that is not newer than the one already there.
Older versions' .exe files are left; delete them by hand when nobody is still copying one.
"""
import datetime as dt
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import updater  # noqa: E402

EXE = os.path.join(ROOT, "dist", "IO Label Maker.exe")


def publish(folder, exe=EXE, version=updater.APP_VERSION, force=False):
    if not os.path.isfile(exe):
        raise SystemExit(f"No build at {exe}. Run build.bat first.")
    if not os.path.isdir(folder):
        raise SystemExit(f"Can't reach {folder}.")
    try:
        current = updater.read_manifest(folder)
    except updater.UpdateError:
        current = None
    if current and not force and not updater.is_newer(version, current.version):
        raise SystemExit(f"The folder already has {current.version}; raise updater.APP_VERSION "
                         f"(now {version}) and rebuild first.")
    name = f"IO Label Maker {version}.exe"
    dest = os.path.join(folder, name)
    tmp = dest + ".part"
    shutil.copyfile(exe, tmp)
    digest = updater.sha256_of(exe)
    if updater.sha256_of(tmp) != digest:
        os.remove(tmp)
        raise SystemExit("The copy does not match the build; nothing published.")
    os.replace(tmp, dest)
    manifest = {"version": version, "file": name, "sha256": digest, "size": os.path.getsize(exe),
                "published": dt.datetime.now().isoformat(timespec="seconds")}
    mtmp = os.path.join(folder, updater.MANIFEST + ".part")
    with open(mtmp, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    os.replace(mtmp, os.path.join(folder, updater.MANIFEST))
    print(f"Published {version}: {dest}")
    print(f"sha256 {digest}")
    return manifest


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--force"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    publish(args[0], force="--force" in sys.argv)
