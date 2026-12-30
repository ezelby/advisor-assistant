"""Advisor Assistant engine. Python standard library only, so nothing needs installing on an advisor's computer."""
import json
import os

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ENGINE)  # the plugin folder
with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as _f:
    VERSION = json.load(_f)["version"]


class UserError(Exception):
    """A problem worth explaining in plain words. The CLI prints the message with no traceback."""


def home():
    """The agency's own folder: profile, voice, templates, trips. Never inside the plugin, so updates can't touch it."""
    return os.path.abspath(os.path.expanduser(os.environ.get("ADVISOR_ASSISTANT_HOME", "~/AdvisorAssistant")))
