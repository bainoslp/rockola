"""Comprobador silencioso de actualizaciones (GitHub Releases). Nunca muestra errores ni bloquea el arranque."""
import re
import json
import threading
import urllib.request

APP_VERSION = "0.1.2"
GITHUB_USER = "bainoslp"          # usuario de GitHub (repo: rockola)
GITHUB_REPO = "rockola"
CHECK_DELAY_S = 3
TIMEOUT_S = 6

_SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$")


def parse_semver(v: str):
    m = _SEMVER.match((v or "").strip())
    if not m:
        return None
    pre = m.group(4)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), pre.split(".") if pre else None)


def _cmp_pre(a, b):
    if a is None and b is None: return 0
    if a is None: return 1            # sin prerelease > con prerelease
    if b is None: return -1
    for x, y in zip(a, b):
        if x == y: continue
        xi, yi = x.isdigit(), y.isdigit()
        if xi and yi: return -1 if int(x) < int(y) else 1
        if xi: return -1
        if yi: return 1
        return -1 if x < y else 1
    return (len(a) > len(b)) - (len(a) < len(b))


def is_newer(remote: str, local: str = APP_VERSION) -> bool:
    r, l = parse_semver(remote), parse_semver(local)
    if not r or not l:
        return False
    if r[:3] != l[:3]:
        return r[:3] > l[:3]
    return _cmp_pre(r[3], l[3]) > 0


def releases_url() -> str:
    return f"https://api.github.com/repos/{GITHUB_USER}/{GITHUB_REPO}/releases/latest"


def fetch_latest(opener=None):
    """Devuelve {'version','url','notes'} si hay versión superior; si no o ante cualquier fallo, None."""
    if not GITHUB_USER:
        return None
    try:
        req = urllib.request.Request(releases_url(), headers={"Accept": "application/vnd.github+json", "User-Agent": "Rockola-UpdateChecker"})
        with (opener or urllib.request.urlopen)(req, timeout=TIMEOUT_S) as r:
            data = json.loads(r.read().decode("utf-8"))
        tag = str(data.get("tag_name", ""))
        url = str(data.get("html_url", ""))
        if is_newer(tag) and url.startswith("https://github.com/"):
            return {"version": tag.lstrip("v"), "url": url, "notes": str(data.get("body", ""))[:600]}
    except Exception:
        pass
    return None


class UpdateChecker:
    """start() lanza un hilo daemon que espera CHECK_DELAY_S y consulta una sola vez; on_update(info) se llama si hay novedad."""
    def __init__(self, on_update, delay=CHECK_DELAY_S, fetch=fetch_latest):
        self.on_update, self.delay, self._fetch = on_update, delay, fetch
        self.result = None

    def start(self):
        t = threading.Timer(self.delay, self._run)
        t.daemon = True
        t.start()
        return t

    def _run(self):
        try:
            self.result = self._fetch()
            if self.result:
                self.on_update(self.result)
        except Exception:
            pass


def run_tests():
    assert is_newer("0.1.0", "0.1.0-beta") and not is_newer("0.1.0-beta", "0.1.0")
    assert is_newer("v0.2.0-beta", "0.1.9") and not is_newer("0.1.0-beta", "0.1.0-beta")
    assert is_newer("0.1.0-beta.2", "0.1.0-beta.1") and is_newer("0.1.0-rc.1", "0.1.0-beta.9")
    assert not is_newer("basura", "0.1.0") and fetch_latest() is None
    return "ok"


if __name__ == "__main__":
    print(run_tests())
