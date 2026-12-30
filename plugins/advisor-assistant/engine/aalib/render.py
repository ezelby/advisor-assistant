"""Turns a playbook template into instructions for one agency.

  {{agency.name}}                  a profile value (an unknown or empty one is an error, never a silent blank)
  {{agency.instagram|none}}        with a fallback when empty
  {{#if process.planning_fee}} … {{#else}} … {{/if}}     also: !x, x == "y", x != "y", a and b, a or b
  {{#each team}} … {{this.name}} … {{/each}}
  {{do email.draft}}               the guide for that job in the agency's own tool
  {{> _tracker-rules}}             another playbook file
"""
import os, re

from . import ROOT, UserError
from . import tools as toolbox

PLAYBOOKS = os.path.join(ROOT, "playbooks")
TOKEN = re.compile(r"\{\{\s*(.*?)\s*\}\}", re.S)
# A block tag alone on its line shouldn't leave a blank line behind.
ALONE = re.compile(r"^[ \t]*(\{\{\s*(?:#if [^}]*|#else|/if|#each [^}]*|/each)\s*\}\})[ \t]*\n", re.M)
MISSING = object()


def look(ctx, dotted):
    cur = ctx
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return MISSING
    return cur


def truth(ctx, expr, where):
    expr = expr.strip()
    if " or " in expr:
        return any(truth(ctx, e, where) for e in expr.split(" or "))
    if " and " in expr:
        return all(truth(ctx, e, where) for e in expr.split(" and "))
    m = re.fullmatch(r'([\w.]+)\s*(==|!=)\s*"([^"]*)"', expr)
    if m:
        v = look(ctx, m.group(1))
        if v is MISSING:
            raise UserError(f"{where}: unknown value '{m.group(1)}'")
        return (str(v) == m.group(3)) == (m.group(2) == "==")
    neg, name = expr.startswith("!"), expr.lstrip("!").strip()
    v = look(ctx, name)
    if v is MISSING:
        raise UserError(f"{where}: unknown value '{name}'")
    return (not v) if neg else bool(v)


def tree(text, where):
    """Nested blocks: ('t', text) | ('v', expr) | ('if', expr, yes, no) | ('each', expr, body)."""
    text = ALONE.sub(r"\1", text)
    root, stack, pos = [], [], 0
    cur = root
    for m in TOKEN.finditer(text):
        cur.append(("t", text[pos:m.start()]))
        pos, tag = m.end(), m.group(1)
        if tag.startswith("#if "):
            node = ["if", tag[4:], [], []]
            cur.append(node); stack.append((node, cur)); cur = node[2]
        elif tag == "#else":
            if not stack or stack[-1][0][0] != "if":
                raise UserError(f"{where}: stray #else")
            cur = stack[-1][0][3]
        elif tag.startswith("#each "):
            node = ["each", tag[6:].strip(), []]
            cur.append(node); stack.append((node, cur)); cur = node[2]
        elif tag in ("/if", "/each"):
            if not stack or stack[-1][0][0] != tag[1:]:
                raise UserError(f"{where}: stray {tag}")
            _, cur = stack.pop()
        else:
            cur.append(("v", tag))
    if stack:
        raise UserError(f"{where}: {stack[-1][0][0]} block never closed")
    cur.append(("t", text[pos:]))
    return root


def show(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (list, tuple)):
        return ", ".join(str(x) for x in v)
    return str(v)


def run(nodes, ctx, where, depth):
    out = []
    for n in nodes:
        if n[0] == "t":
            out.append(n[1])
        elif n[0] == "if":
            out.append(run(n[2] if truth(ctx, n[1], where) else n[3], ctx, where, depth))
        elif n[0] == "each":
            seq = look(ctx, n[1])
            if seq is MISSING:
                raise UserError(f"{where}: unknown list '{n[1]}'")
            out += [run(n[2], dict(ctx, this=x), where, depth) for x in seq]
        else:
            tag = n[1]
            if tag.startswith("> "):
                # a playbook run from inside another: its reader already has the shared parts
                out.append("" if ctx.get("without_shared") else render_file(tag[2:].strip(), ctx, depth + 1))
            elif tag.startswith("do "):
                slot, _, op = tag[3:].strip().partition(".")
                txt = toolbox.job(ctx, slot, op)
                out.append(render(txt, dict(ctx, tool=ctx["tools"][slot]), f"{slot} guide", depth + 1))
            else:
                name, bar, fallback = tag.partition("|")
                v = look(ctx, name.strip())
                if v is MISSING:
                    raise UserError(f"{where}: unknown value '{name.strip()}'")
                if v in ("", None, []):
                    if not bar:
                        raise UserError(f"{where}: '{name.strip()}' is empty in the agency profile")
                    v = fallback.strip()
                out.append(show(v))
    return "".join(out)


def render(text, ctx, where="template", depth=0):
    if depth > 8:
        raise UserError(f"{where}: playbooks include each other in a loop")
    return re.sub(r"\n{3,}", "\n\n", run(tree(text, where), ctx, where, depth))


def render_file(name, ctx, depth=0):
    f = os.path.join(PLAYBOOKS, name + ".md")
    if not os.path.exists(f):
        raise UserError(f"No playbook called '{name}'")
    with open(f, encoding="utf-8") as fh:
        return render(fh.read(), ctx, f"playbook {name}", depth)
