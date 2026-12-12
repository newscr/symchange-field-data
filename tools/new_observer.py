#!/usr/bin/env python3
"""Invites a further observer to SymChange bird capture.

The script asks who (name and e-mail address), opens the page of GitHub on which you create an access
token for this person, checks the token you paste, and opens an e-mail in your mail program: a draft
with the setup link for this person, which you can revise before you send it.

One token per person: each token carries the name of its observer on GitHub. Deleting it there locks
out this person only (GitHub, Settings, Developer settings, Personal access tokens, Fine-grained tokens).

What is kept where
    tools/observer_settings.json   address of the page, repository, folder: asked at the first run. No secrets.
    tools/invitation_template.txt  the text of the e-mail, to be changed as you like.
    The token is written nowhere by this script. It stands in the setup link of the e-mail only.
    If no draft opens in the mail program, the script offers to write the e-mail as two files into the folder
    SymChange_invitations on the Desktop (not into this folder, which is a repository). These files hold
    the setup link and with it the token: delete them after sending.

Usage (in the folder of the data repository; in VS Code: open this file, "Run Python File"):
    python3 tools/new_observer.py

Needs Python 3.8 or newer, no further packages.
"""
import argparse
import base64
import getpass
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import date, timedelta
from email.message import EmailMessage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SETTINGS = os.path.join(HERE, "observer_settings.json")
TEMPLATE = os.path.join(HERE, "invitation_template.txt")
API = "https://api.github.com"
TOKEN_PAGE = "https://github.com/settings/personal-access-tokens/new"
DEFAULTS = {"page": "", "repository": "", "folder": "data", "branch": "", "token_days": 365, "sender": "", "guide": ""}
DEFAULT_TEMPLATE = """Subject: SymChange bird capture: your access

Dear {name},

you are set up as an observer for the SymChange data entry page (bird capture and blood sampling).

Page: {page}
Your setup link: {link}

How to start is on the first page of the guide for observers: open the page, paste the setup link into Setup, give the device a name, save.

The setup link contains your personal access key, valid until {expires}. Please treat it like a password and do not pass it on. If a device is lost, tell me: I can block your key without affecting the other observers.

Best regards
{sender}
"""


def say(text=""):
    print(text, flush=True)


def ask(question, default=""):
    """Asks on the console; an empty answer gives the default."""
    try:
        answer = input(f"{question}{' [' + default + ']' if default else ''}: ").strip()
    except EOFError:
        answer = ""
    return answer or default


def yes(question, default=False):
    answer = ask(question + (" (Y/n)" if default else " (y/N)")).lower()
    return default if not answer else answer in ("y", "yes", "j", "ja")


def repository_of_folder():
    """owner/name of the repository this folder was cloned from, or ''."""
    try:
        url = subprocess.run(["git", "-C", REPO, "config", "--get", "remote.origin.url"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    m = re.search(r"github\.com[:/]+([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$", url)
    return f"{m.group(1)}/{m.group(2)}" if m else ""


def clean_repository(text):
    text = text.strip()
    m = re.search(r"github\.com[:/]+([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$", text)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return text.strip("/")


def load_settings(path, interactive):
    s = dict(DEFAULTS)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    changed = False
    if not s["page"]:
        if not interactive:
            raise SystemExit("The address of the page is not set: run the script once without options, or fill in " + path)
        say("First run: two questions about your setup. The answers are kept in tools/observer_settings.json.")
        s["page"] = ask("Address of the data entry page (as the observers open it, https://...)")
        changed = True
    if not s["repository"]:
        if not interactive:
            raise SystemExit("The repository is not set: run the script once without options, or fill in " + path)
        s["repository"] = clean_repository(ask("Data repository (owner/name)", repository_of_folder()))
        changed = True
    if interactive and not s["sender"]:
        s["sender"] = ask("Your name, as it stands under the e-mail")
        changed = True
    s["page"] = s["page"].strip()
    if not re.match(r"^https?://", s["page"]):
        raise SystemExit("The address of the page must start with https:// (" + s["page"] + ")")
    s["page"] = re.sub(r"[?#].*$", "", s["page"])
    s["repository"] = clean_repository(s["repository"])
    if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", s["repository"]):
        raise SystemExit("Write the repository as owner/name (" + s["repository"] + ")")
    try:
        s["token_days"] = min(365, max(1, int(s["token_days"])))
    except (TypeError, ValueError):
        s["token_days"] = 365
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return s


def load_template(path):
    """Returns (subject, body). The file is written at the first run so that it can be changed."""
    if not os.path.isfile(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(DEFAULT_TEMPLATE)
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    subject = "SymChange bird capture: your access"
    m = re.match(r"^Subject:[ \t]*(.*)\n+", text)
    if m:
        subject, text = m.group(1).strip() or subject, text[m.end():]
    return subject, text.strip() + "\n"


def fill(text, values):
    """Replaces {name}, {link} ... ; other curly brackets stay as they are."""
    return re.sub(r"\{([a-z_]+)\}", lambda m: str(values.get(m.group(1), m.group(0))), text)


def token_page(settings, name):
    owner = settings["repository"].split("/")[0]
    query = {
        "name": ("SymChange " + name)[:40],
        "description": "SymChange bird capture: upload of field data by " + name,
        "target_name": owner,
        "expires_in": str(settings["token_days"]),
        "contents": "write",
    }
    return TOKEN_PAGE + "?" + urllib.parse.urlencode(query)


def github(api, path, token):
    """Returns (status, error text). status 0: GitHub was not reached."""
    req = urllib.request.Request(api.rstrip("/") + path, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "symchange-new-observer"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.reason or ""
    except (urllib.error.URLError, OSError) as e:
        return 0, str(getattr(e, "reason", e))


def check_token(api, settings, token):
    """Returns (ok, message). The right to write cannot be tested without writing: the page tests it at the first upload."""
    repo, folder = settings["repository"], settings["folder"].strip("/")
    status, why = github(api, "/repos/" + repo, token)
    if status == 0:
        return None, "GitHub was not reached (" + why + "): the token is not checked."
    if status == 401:
        return False, "GitHub rejects this token. Was it copied completely?"
    if status in (403, 404):
        return False, ("The token does not reach the repository " + repo + ". On the page of GitHub choose "
                       '"Only select repositories" and this repository.')
    if status != 200:
        return False, "GitHub answers with " + str(status) + " " + why + "."
    ref = "?ref=" + urllib.parse.quote(settings["branch"]) if settings["branch"] else ""
    status, why = github(api, "/repos/" + repo + "/contents/" + urllib.parse.quote(folder) + ref, token)
    if status == 403:
        return False, 'The token may not read the files of the repository. Set "Contents" to "Read and write".'
    if status not in (200, 404):                     # 404: the folder does not exist yet, the first upload creates it
        return None, "The folder " + folder + " could not be looked at (" + str(status) + "): the token is not checked completely."
    return True, "The token reaches " + repo + "."


def setup_link(settings, token, observer):
    data = {"r": settings["repository"], "f": settings["folder"].strip("/"), "b": settings["branch"], "t": token, "o": observer}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return settings["page"] + "#setup=" + base64.urlsafe_b64encode(text).decode("ascii").rstrip("=")


def desktop():
    """The Desktop of this user, also where it was moved (OneDrive) or has another name."""
    found = []
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf) == 0:      # CSIDL_DESKTOPDIRECTORY
                found.append(buf.value)
        except Exception:                                    # no such call on this system: the candidates below
            pass
    home = os.path.expanduser("~")
    for base in (os.environ.get("OneDrive", ""), home):
        for name in ("Desktop", "Schreibtisch"):
            if base:
                found.append(os.path.join(base, name))
    for path in found:
        if path and os.path.isdir(path):
            return path
    return home


def file_name(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "observer"


def write_files(folder, name, email, subject, body, guide):
    """The e-mail as a draft file (.eml) and as plain text. Both hold the setup link: delete them after sending."""
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, "invitation_" + file_name(name))
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write("To: " + email + "\nSubject: " + subject + "\n\n" + body)
    msg = EmailMessage()
    msg["To"] = email
    msg["Subject"] = subject
    msg["X-Unsent"] = "1"                                    # mail programs open the file as a draft, not as a received e-mail
    msg.set_content(body)
    if guide and os.path.isfile(guide):
        with open(guide, "rb") as f:
            data = f.read()
        kind = ("vnd.openxmlformats-officedocument.wordprocessingml.document" if guide.lower().endswith(".docx")
                else "pdf" if guide.lower().endswith(".pdf") else "octet-stream")
        msg.add_attachment(data, maintype="application", subtype=kind, filename=os.path.basename(guide))
    with open(base + ".eml", "wb") as f:
        f.write(bytes(msg))
    return base + ".eml", base + ".txt"


def open_folder(path):
    try:
        if os.name == "nt":
            os.startfile(path)                               # noqa: only on Windows
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser(description="Invite a further observer to SymChange bird capture")
    ap.add_argument("--name", help="name of the observer (otherwise asked)")
    ap.add_argument("--email", help="e-mail address of the observer (otherwise asked)")
    ap.add_argument("--settings", default=SETTINGS, help="file with page address and repository (default: tools/observer_settings.json)")
    ap.add_argument("--template", default=TEMPLATE, help="text of the e-mail (default: tools/invitation_template.txt)")
    ap.add_argument("--token-stdin", action="store_true", help="read the token from standard input instead of asking (for tests)")
    ap.add_argument("--files", action="store_true", help="write the e-mail as files without asking")
    ap.add_argument("--out", help="folder for these files (default: SymChange_invitations on the Desktop)")
    ap.add_argument("--no-open", action="store_true", help="open neither the browser nor the mail program (for tests)")
    ap.add_argument("--api", default=API, help=argparse.SUPPRESS)
    args = ap.parse_args()
    interactive = not args.token_stdin

    say("SymChange bird capture: invite a further observer")
    say("=================================================")
    settings = load_settings(args.settings, interactive)
    subject, template = load_template(args.template)
    say("Page:       " + settings["page"])
    say("Repository: " + settings["repository"] + ", folder " + (settings["folder"] or "(none)"))
    say()

    name = (args.name or ask("Name of the observer")).strip()
    if not name:
        raise SystemExit("No name given.")
    email = (args.email or ask("E-mail address")).strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise SystemExit("This is not an e-mail address: " + email)

    url = token_page(settings, name)
    expires = date.today() + timedelta(days=settings["token_days"])
    say()
    say("1. The page of GitHub for a new token opens in the browser, filled in for " + name + ".")
    say('   There: under "Repository access" choose "Only select repositories" and ' + settings["repository"] + ".")
    say('   Check that "Contents" stands on "Read and write". Leave the rest. Press "Generate token" and copy the token.')
    say("   If the browser does not open, this is the address:")
    say("   " + url)
    if not args.no_open:
        webbrowser.open(url)
    say()

    while True:
        if args.token_stdin:
            token = sys.stdin.readline().strip()
        else:
            token = getpass.getpass("2. Paste the token here and press Enter (it is not shown): ").strip()
        if not token:
            raise SystemExit("No token given. Nothing was written.")
        if not token.startswith("github_pat_"):
            say("   This does not look like a fine-grained token (they start with github_pat_).")
            if args.token_stdin or not yes("   Enter it again?", True):
                raise SystemExit("Stopped. Nothing was written.")
            continue
        ok, message = check_token(args.api, settings, token)
        say("   " + message)
        if ok:
            break
        if args.token_stdin:
            if ok is None:
                break
            raise SystemExit("Stopped. Nothing was written.")
        if ok is None and yes("   Go on without the check?"):
            break
        if not yes("   Enter the token again?", True):
            raise SystemExit("Stopped. Nothing was written.")

    link = setup_link(settings, token, name)
    body = fill(template, {"name": name, "email": email, "link": link, "page": settings["page"],
                           "expires": expires.strftime("%d %B %Y").lstrip("0"), "sender": settings["sender"],
                           "repository": settings["repository"]})
    subject = fill(subject, {"name": name})

    say()
    say("3. The e-mail to " + email + " opens as a draft in your mail program. Revise it, attach the guide for observers, send it.")
    if not args.no_open:
        webbrowser.open("mailto:" + urllib.parse.quote(email) + "?subject=" + urllib.parse.quote(subject) + "&body=" + urllib.parse.quote(body))
    files = args.files or (interactive and not yes("   Did the draft open?", True))
    if files:
        folder = args.out or os.path.join(desktop(), "SymChange_invitations")
        eml, txt = write_files(folder, name, email, subject, body, settings["guide"])
        say("   Written: " + eml)
        say("            " + txt)
        say("   Open the first file: most mail programs show it as a draft. Otherwise copy the text of the second one.")
        say("   Both files hold the setup link with the token: delete them after sending.")
        if not args.no_open:
            open_folder(folder)
    say()
    say("Done. The token of " + name + " is valid until " + expires.strftime("%d %B %Y").lstrip("0") + ".")
    say("To lock this person out later: GitHub, Settings, Developer settings, Personal access tokens,")
    say('Fine-grained tokens, "' + ("SymChange " + name)[:40] + '", Delete.')
    if interactive and not args.no_open:
        try:
            input("Press Enter to close.")
        except EOFError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
