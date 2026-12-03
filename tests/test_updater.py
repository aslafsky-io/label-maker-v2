"""Updates from a shared folder (DECISIONS 20). Run: .venv\\Scripts\\python -m pytest -q"""
import hashlib
import json
import os
import sys
import time

import pytest

import updater

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import publish_update  # noqa: E402


def make_build(path, content):
    with open(path, "wb") as fh:
        fh.write(content)
    return path


def test_versions():
    assert updater.parse_version("2.1") == (2, 1, 0, 0)
    assert updater.is_newer("2.10.0", "2.9.9") and not updater.is_newer("2.1.0", "2.1")
    for bad in ("", "v2", "2.x", None, "1.2.3.4.5"):
        with pytest.raises(updater.UpdateError):
            updater.parse_version(bad)


def test_manifest_errors(tmp_path):
    with pytest.raises(updater.UpdateError, match="No update folder"):
        updater.check("")
    with pytest.raises(updater.UpdateError, match="Can't reach"):
        updater.check(str(tmp_path / "missing"))
    with pytest.raises(updater.UpdateError, match="no latest.json"):
        updater.check(str(tmp_path))
    (tmp_path / "latest.json").write_text("{nope", encoding="utf-8")
    with pytest.raises(updater.UpdateError, match="Could not read"):
        updater.check(str(tmp_path))
    good = {"version": "9.0.0", "file": "IO Label Maker 9.0.0.exe", "sha256": "a" * 64, "size": 5}
    for bad in ({**good, "file": "..\\evil.exe"}, {**good, "file": "x.bat"}, {**good, "sha256": "xyz"},
                {**good, "size": 0}, {**good, "version": "nine"}):
        (tmp_path / "latest.json").write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(updater.UpdateError):
            updater.check(str(tmp_path))


def test_publish_then_check(tmp_path, monkeypatch):
    share = tmp_path / "share"
    share.mkdir()
    build = make_build(tmp_path / "build.exe", b"new build " * 1000)
    m = publish_update.publish(str(share), exe=str(build), version="9.0.0")
    assert (share / "IO Label Maker 9.0.0.exe").read_bytes() == build.read_bytes()
    assert json.loads((share / "latest.json").read_text(encoding="utf-8")) == m
    assert m["sha256"] == hashlib.sha256(build.read_bytes()).hexdigest()
    assert not [p for p in os.listdir(share) if p.endswith(".part")]
    u = updater.check(str(share))
    assert u.version == "9.0.0" and u.path == str(share / "IO Label Maker 9.0.0.exe")
    # the same or an older version is not offered, and is not published over a newer one
    monkeypatch.setattr(updater, "APP_VERSION", "9.0.0")
    assert updater.check(str(share)) is None
    with pytest.raises(SystemExit, match="already has 9.0.0"):
        publish_update.publish(str(share), exe=str(build), version="8.0.0")


def test_install_replaces_the_exe_and_keeps_the_old_one_aside(tmp_path):
    share = tmp_path / "share"
    share.mkdir()
    publish_update.publish(str(share), exe=str(make_build(tmp_path / "b.exe", b"NEW" * 500)), version="9.0.0")
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    exe = make_build(app_dir / "IO Label Maker.exe", b"OLD")
    u = updater.check(str(share))
    assert updater.install(u, exe=str(exe)) == str(exe)
    assert exe.read_bytes() == b"NEW" * 500
    assert (app_dir / "IO Label Maker.exe.old").read_bytes() == b"OLD"
    assert not (app_dir / "IO Label Maker.exe.new").exists()
    updater.remove_old(str(exe))
    assert not (app_dir / "IO Label Maker.exe.old").exists()


def test_install_refuses_a_bad_copy_and_changes_nothing(tmp_path):
    share = tmp_path / "share"
    share.mkdir()
    publish_update.publish(str(share), exe=str(make_build(tmp_path / "b.exe", b"NEW" * 500)), version="9.0.0")
    (share / "IO Label Maker 9.0.0.exe").write_bytes(b"NEW" * 499 + b"BAD")  # same size, other content
    exe = make_build(tmp_path / "IO Label Maker.exe", b"OLD")
    with pytest.raises(updater.UpdateError, match="does not match"):
        updater.install(updater.check(str(share)), exe=str(exe))
    assert exe.read_bytes() == b"OLD" and sorted(os.listdir(tmp_path)) == ["IO Label Maker.exe", "b.exe", "share"]


def test_from_source_never_installs():
    assert not updater.can_install()  # pytest runs from source


# ---------------------------------------------------------------- the window
import app as appmod  # noqa: E402

appmod.prepare_process()


def pump(w, secs=0.3):
    end = time.time() + secs
    while time.time() < end:
        w.update()
        time.sleep(0.01)


@pytest.fixture
def a(monkeypatch, tmp_path):
    monkeypatch.setenv("LABELMAKER_SETTINGS_DIR", str(tmp_path / "settings"))
    w = appmod.App()
    w.update()
    yield w
    try:
        w.destroy()
    except Exception:  # noqa: BLE001
        pass


def test_header_shows_an_available_update(a, tmp_path):
    share = tmp_path / "share"
    share.mkdir()
    publish_update.publish(str(share), exe=str(make_build(tmp_path / "b.exe", b"x" * 100)), version="9.0.0")
    pump(a, 2.0)
    assert a.updates_btn.cget("text") == "UPDATES"  # no folder set: nothing checked
    a.settings.set("update_folder", str(share))
    a.check_for_update()
    end = time.time() + 5
    while a.update_found is None and time.time() < end:
        pump(a, 0.05)
    assert a.update_found.version == "9.0.0"
    assert a.updates_btn.cget("text") == "UPDATE TO 9.0.0"
    assert "9.0.0" in a.status.cget("text")


def test_updates_dialog(a, tmp_path, monkeypatch):
    dlg = appmod.UpdatesDialog(a)
    pump(a, 0.3)
    assert "Choose the update folder" in dlg.result_line.cget("text") and dlg.update_btn.instate(["disabled"])
    share = tmp_path / "share"
    share.mkdir()
    monkeypatch.setattr(appmod.filedialog, "askdirectory", lambda **kw: str(share))
    dlg.browse()
    end = time.time() + 5
    while "Checking" in dlg.result_line.cget("text") and time.time() < end:
        pump(a, 0.05)
    assert dlg.result_line.kind == "error" and "no latest.json" in dlg.result_line.cget("text")
    assert a.settings["update_folder"] == str(share)
    publish_update.publish(str(share), exe=str(make_build(tmp_path / "b.exe", b"NEW" * 100)), version="9.0.0")
    dlg.check()
    while "Checking" in dlg.result_line.cget("text") and time.time() < end:
        pump(a, 0.05)
    assert "runs from source" in dlg.result_line.cget("text") and dlg.update_btn.instate(["disabled"])
    # as a built .exe: UPDATE copies, swaps and restarts
    exe = make_build(tmp_path / "IO Label Maker.exe", b"OLD")
    monkeypatch.setattr(updater, "can_install", lambda: True)
    monkeypatch.setattr(appmod.sys, "executable", str(exe))
    started, closed = [], []
    monkeypatch.setattr(updater, "restart", lambda p: started.append(p))
    monkeypatch.setattr(a, "destroy", lambda: closed.append(True))
    dlg.check()
    end = time.time() + 5
    while "Checking" in dlg.result_line.cget("text") and time.time() < end:
        pump(a, 0.05)
    assert dlg.update_btn.instate(["!disabled"])
    dlg.update_btn.invoke()
    end = time.time() + 5
    while not closed and time.time() < end:
        pump(a, 0.05)
    assert started == [str(exe)] and closed and exe.read_bytes() == b"NEW" * 100
    dlg.destroy()
