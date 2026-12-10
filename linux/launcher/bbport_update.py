# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""The launcher's version, and updates of the AppImage from this fork's GitHub releases.

Releases are tagged <upstream version>-linux.<n> (0.4-linux.1, 0.5-linux.1) and carry the
AppImage as an asset. An update downloads it next to the running AppImage ($APPIMAGE) and
renames it over that file: the running copy keeps its own mount, and the next start is the new
version. Without an AppImage (a git checkout) the launcher only links the release.
"""
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.request

# mzing's version, shared with the Windows port (0.1.0); a change for Linux alone adds -linux.<N>
# (0.1.0-linux.1). GitHub release tags are linux-v<VERSION>.
VERSION = "0.1.4-linux.1"


def _build():
    """The commit, branch and date of a packaged build (BUILD, written by
    packaging/appimage-sharun.sh next to run.sh), or "" (a git checkout, the Nix package)."""
    try:
        return (Path(__file__).resolve().parent.parent / "BUILD").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


BUILD = _build()
# The version as the About page shows it: a test build (a branch other than main) says which.
VERSION_TEXT = f"{VERSION} (build {BUILD})" if BUILD else VERSION
# mzing's repository: both ports' releases, the Linux ones tagged linux-v<VERSION>.
REPOSITORY = "mzIngDev/mzing-bloodborne"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"
UPSTREAM_URL = "https://github.com/deadinside28/bloodborne_pc"
WINDOWS_URL = "https://github.com/Supermedo/bloodborne_pc"
LICENSE_URL = f"{REPOSITORY_URL}/blob/main/LICENSE"
# The players' guide (GitHub Pages, built from docs/: mkdocs.yml).
GUIDE_URL = "https://ayozetr.github.io/bloodborne_linux/"
KOFI_URL = "https://ko-fi.com/ayozetr"
RELEASES_URL = f"{REPOSITORY_URL}/releases"
RELEASES_API = f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=100"
# The first release whose launcher updates itself: an older one (0.4-linux.1) could not come back.
OLDEST_CHOICE = "0.1.0"  # mzing's first release


def version_key(tag):
    """Comparable key of a version or tag (0.1.0 -> (0, 1, 0, 0), linux-v0.1.0-linux.2 -> (0, 1, 0, 2));
    None for another scheme."""
    match = re.fullmatch(r"(?:linux-)?v?(\d+)\.(\d+)(?:\.(\d+))?(?:-linux\.(\d+))?", tag.strip())
    if not match:
        return None
    major, minor, patch, build = match.groups()
    return int(major), int(minor), int(patch or 0), int(build or 0)


def is_newer(tag, current=VERSION):
    new, old = version_key(tag), version_key(current)
    return new is not None and old is not None and new > old


def fetch_json(url, timeout=10):
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json", "User-Agent": f"bbport-launcher/{VERSION}"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)


def release_info(data):
    """{"tag", "url", "appimage", "size", "date"} of one release ("appimage" None without one)."""
    asset = next((a for a in data.get("assets", []) if a.get("name", "").endswith(".AppImage")), None)
    # "tag" is the version (linux-v dropped), as VERSION is written: the launcher compares the two.
    return {"tag": re.sub(r"^linux-v", "", data.get("tag_name", "")), "url": data.get("html_url", RELEASES_URL),
            "appimage": asset and asset.get("browser_download_url"),
            "size": asset and asset.get("size"), "date": (data.get("published_at") or "")[:10]}


def latest_release(url=RELEASES_API, timeout=10):
    """The newest Linux release (release_info), or {"tag": ""} without one. Not GitHub's "latest":
    the repository's newest release may be the Windows port's."""
    found = releases(url, timeout)
    return found[0] if found else {"tag": "", "url": RELEASES_URL, "appimage": None, "size": None, "date": ""}


def releases(url=RELEASES_API, timeout=10):
    """The versions the launcher can install, newest first: published releases tagged
    <upstream>-linux.<n> with an AppImage, from OLDEST_CHOICE on (test builds, pre-releases and
    drafts are left out)."""
    oldest = version_key(OLDEST_CHOICE)
    found = [release_info(data) for data in fetch_json(url, timeout)
             if not data.get("prerelease") and not data.get("draft")]
    found = [r for r in found
             if r["appimage"] and version_key(r["tag"]) and version_key(r["tag"]) >= oldest]
    return sorted(found, key=lambda r: version_key(r["tag"]), reverse=True)


def running_appimage():
    """The AppImage this launcher runs from, when it is one and can be replaced."""
    path = os.environ.get("APPIMAGE")
    # Under RecompLauncher (#66) it installs every release itself: the port never replaces itself.
    if not path or os.environ.get("RECOMPLAUNCHER") == "1":
        return None
    path = Path(path)
    return path if path.is_file() and os.access(path.parent, os.W_OK) else None


def install(url, target, progress=None, chunk=1 << 20):
    """Downloads `url` next to `target` and renames it over `target`, executable.
    progress(done, total) after every chunk; total is 0 when the server does not say."""
    request = urllib.request.Request(url, headers={"User-Agent": f"bbport-launcher/{VERSION}"})
    handle, partial = tempfile.mkstemp(prefix=".bbport-update-", dir=target.parent)
    try:
        with os.fdopen(handle, "wb") as out, urllib.request.urlopen(request, timeout=30) as reply:
            total = int(reply.headers.get("Content-Length") or 0)
            done = 0
            while block := reply.read(chunk):
                out.write(block)
                done += len(block)
                if progress:
                    progress(done, total)
        if total and done != total:
            raise OSError(f"download ended at {done} of {total} bytes")
        os.chmod(partial, 0o755)
        os.replace(partial, target)
    except BaseException:
        Path(partial).unlink(missing_ok=True)
        raise
