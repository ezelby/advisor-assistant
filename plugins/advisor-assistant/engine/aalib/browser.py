"""Find a Chrome-family browser on this computer, and use it quietly to turn a page into an image or PDF."""
import os, shutil, subprocess, tempfile
from pathlib import Path

from . import UserError

MAC = ["Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"]
WIN = [r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe", r"BraveSoftware\Brave-Browser\Application\brave.exe"]


def find():
    if os.environ.get("AA_BROWSER"):
        return os.environ["AA_BROWSER"]
    paths = [f"{r}/Applications/{n}.app/Contents/MacOS/{n}" for n in MAC for r in ("", os.path.expanduser("~"))]
    for root in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        paths += [os.path.join(os.environ[root], w) for w in WIN if os.environ.get(root)]
    paths += [shutil.which(n) or "" for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")]
    return next((x for x in paths if x and os.path.exists(x)), None)


def run(html_file, *flags, out):
    exe = find()
    if not exe:
        raise UserError("This needs Chrome or Edge installed on this computer.")
    # Its own profile folder, so it never touches (or waits for) the advisor's open Chrome.
    prof = tempfile.mkdtemp()
    try:
        r = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}", "--virtual-time-budget=6000",
                            *flags, Path(html_file).resolve().as_uri()], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise UserError("The browser took too long to make the file. Try again.")
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    if r.returncode or not os.path.exists(out):
        raise UserError(f"The browser couldn't make {out}: {r.stderr[-400:]}")
    return out


def shot(html_file, png, w, h):
    return run(html_file, "--hide-scrollbars", "--force-device-scale-factor=1", f"--window-size={w},{h}", f"--screenshot={png}", out=png)


def pdf(html_file, out):
    return run(html_file, "--no-pdf-header-footer", f"--print-to-pdf={out}", out=out)
