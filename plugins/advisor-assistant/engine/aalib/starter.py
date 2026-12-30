"""A starter file: what's already known about an agency before its setup day, so setup begins half done.

It's a zip with starter.json (what's known, where to find the rest, what's a guess, what only they can answer), agency.json (a draft profile, usually with gaps),
and optionally voice.md, brand/ and emails/ (their own wording for a template). Nothing in it is trusted as final: the owner sees all of it on one page before relying on it.
"""
import json
import os
import re
import zipfile

from . import ROOT, UserError, profile

LISTS = ("known", "find", "check", "ask", "later")
FILES = ("starter.json", "agency.json", "voice.md")


def _allowed(n):
    if n.startswith("emails/"):
        return bool(re.fullmatch(r"emails/[a-z-]+\.md", n)) and os.path.exists(os.path.join(ROOT, *n.split("/")))
    return n in FILES or (n.startswith("brand/") and n.count("/") == 1 and not n.endswith("/") and "\\" not in n and ".." not in n)


def _notes(raw):
    if not isinstance(raw, dict) or not raw.get("for") or any(not isinstance(raw.get(k, []), list) for k in LISTS):
        raise UserError("starter.json needs \"for\" (the agency's name) and lists called " + ", ".join(LISTS))
    return raw


def gaps(raw):
    """What the draft profile still needs before it can be saved, in plain words."""
    return profile.problems(profile.fill(raw))


def make(folder, out):
    if os.path.exists(out):
        raise UserError(f"{out} already exists. Choose another name.")
    names = sorted(os.path.relpath(os.path.join(d, f), folder).replace(os.sep, "/") for d, _, fs in os.walk(folder) for f in fs if not f.startswith("."))
    bad = [n for n in names if not _allowed(n)]
    if bad or not {"starter.json", "agency.json"} <= set(names):
        raise UserError("A starter folder holds starter.json, agency.json and, if you like, voice.md, brand/ and emails/<template id>.md." + (f" It can't hold {bad[0]}." if bad else ""))
    notes, raw = _notes(profile.read_json(os.path.join(folder, "starter.json"))), profile.read_json(os.path.join(folder, "agency.json"))
    if raw.get("agency", {}).get("name") != notes["for"]:
        raise UserError("starter.json and agency.json name different agencies")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(folder, *n.split("/")), n)
    return {"file": os.path.abspath(out), "contains": names, "still_missing": gaps(raw)}


def unpack(zip_path):
    if os.path.exists(profile.path("agency.json")):
        raise UserError("This computer is already set up, so the starter file isn't needed. I didn't change anything.")
    try:
        z = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile):
        raise UserError(f"{zip_path} isn't a starter file")
    with z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if not {"starter.json", "agency.json"} <= set(names) or not all(_allowed(n) for n in names):
            raise UserError("That isn't a starter file, so I didn't open it. If it came from a colleague, it may be a team pack.")
        try:
            _notes(json.loads(z.read("starter.json").decode("utf-8")))
            json.loads(z.read("agency.json").decode("utf-8"))
        except ValueError:
            raise UserError("That starter file is damaged. Ask for a new copy.")
        for n in names:
            # Voice and brand go where setup expects them; the draft profile waits until it has been checked.
            dst = profile.path(*(n.split("/") if n == "voice.md" or n.startswith(("brand/", "emails/")) else ("starter", n)))
            if os.path.exists(dst) and not n.endswith(".json"):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(z.read(n))
    return show()


def waiting():
    return os.path.exists(profile.path("starter", "starter.json")) and not os.path.exists(profile.path("agency.json"))


def show():
    f = profile.path("starter", "starter.json")
    if not os.path.exists(f):
        raise UserError("No starter file has been opened on this computer")
    notes, draft = profile.read_json(f), profile.path("starter", "agency.json")
    return {"for": notes["for"], **{k: notes.get(k, []) for k in LISTS}, "draft_profile": draft, "still_missing": gaps(profile.read_json(draft)),
            "voice_draft": os.path.exists(profile.path("voice.md")), "logo": os.path.isdir(profile.path("brand")),
            "wording_drafts": sorted(f[:-3] for f in os.listdir(profile.path("emails")) if f.endswith(".md")) if os.path.isdir(profile.path("emails")) else []}
