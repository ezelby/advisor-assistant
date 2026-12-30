"""Just enough .xlsx to create, read and edit the trip tracker with no extra software.

Editing changes only the cells asked for. Everything else in the file (formats, dropdowns, columns a person added)
is copied through byte for byte.
"""
import os, re, time, zipfile
from contextlib import contextmanager
from datetime import date, timedelta
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from . import UserError

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
Q = "{%s}" % NS
EPOCH = date(1899, 12, 30)
LAST_ROW = 2000  # dropdowns reach this far

# style ids in the files we create (see _styles)
BODY, HEAD, DATE, MONEY, NOTE, TITLE, BOLD = range(7)


def letters(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def number(col):
    n = 0
    for c in col:
        n = n * 26 + ord(c) - 64
    return n


# ---------------------------------------------------------------- creating

def at(**kw):
    """Attributes for a tag: at(ht=30) -> ' ht="30"'."""
    return "".join(f' {k}="{escape(str(v), {chr(34): "&quot;"})}"' for k, v in kw.items())


def _styles(fill, symbol):
    def font(tag="", color="FF333333", size=10):
        return f'<font>{tag}<sz val="{size}"/><color rgb="{color}"/><name val="Arial"/></font>'

    def xf(num, font_id, fill_id=0, inner=""):
        return ("<xf" + at(numFmtId=num, fontId=font_id, fillId=fill_id, borderId=0, xfId=0, applyNumberFormat=1, applyFont=1,
                           applyFill=1, applyAlignment=int(bool(inner))) + f">{inner}</xf>")

    solid = '<fill><patternFill patternType="solid"><fgColor rgb="FF%s"/><bgColor indexed="64"/></patternFill></fill>' % fill.lstrip("#").upper()
    formats = "<numFmt" + at(numFmtId=164, formatCode="yyyy\\-mm\\-dd") + "/><numFmt" + at(numFmtId=165, formatCode=f'"{symbol}"#,##0') + "/>"
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<styleSheet xmlns="{NS}">'
            f'<numFmts count="2">{formats}</numFmts>'
            f'<fonts count="4">{font()}{font("<b/>")}{font("<i/>", "FF707070")}{font("", "FF333333", 16)}</fonts>'
            f'<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>{solid}</fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            f'<cellXfs count="7">{xf(0, 0)}{xf(0, 1, 2, "<alignment" + at(vertical="center", wrapText=1) + "/>")}'
            f'{xf(164, 0)}{xf(165, 0)}{xf(0, 2)}{xf(0, 3)}{xf(0, 1)}</cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def cell_xml(ref, v, style, formulas=True):
    s = f' s="{style}"' if style is not None else ""
    if v in (None, ""):
        return f'<c r="{ref}"{s}/>' if style is not None else ""
    if isinstance(v, date):
        return f'<c r="{ref}"{s}><v>{(v - EPOCH).days}</v></c>'
    if isinstance(v, bool):
        v = "Yes" if v else "No"
    if isinstance(v, (int, float)):
        return f'<c r="{ref}"{s}><v>{v}</v></c>'
    v = str(v)
    if formulas and v.startswith("="):
        return f'<c r="{ref}"{s}><f>{escape(v[1:])}</f></c>'
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)
    return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>'


class Sheet:
    def __init__(self, name):
        self.name, self.cells, self.cols, self.checks, self.freeze, self.header_height = name, {}, {}, [], None, None

    def put(self, r, c, v, style=BODY):
        self.cells.setdefault(r, {})[c] = (v, style)

    def xml(self, active=False):
        rows = "".join(
            f'<row r="{r}"{at(ht=30, customHeight=1) if r == 1 and self.header_height else ""}>'
            + "".join(cell_xml(f"{letters(c)}{r}", v, s) for c, (v, s) in sorted(cs.items())) + "</row>"
            for r, cs in sorted(self.cells.items()))
        cols = "".join(f'<col min="{c}" max="{c}" width="{w}" style="{s}" customWidth="1"/>' for c, (w, s) in sorted(self.cols.items()))
        pane = ""
        if self.freeze:
            x = number(re.match(r"[A-Z]+", self.freeze).group()) - 1
            split = {"xSplit": x} if x else {}
            pane = "<pane" + at(**split, ySplit=1, topLeftCell=self.freeze, activePane="bottomRight" if x else "bottomLeft", state="frozen") + "/>"
        checks = "".join(f'<dataValidation type="list" allowBlank="1" showErrorMessage="0" sqref="{sq}"><formula1>{escape(f)}</formula1></dataValidation>'
                         for sq, f in self.checks)
        return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="{NS}">'
                f'<sheetViews><sheetView{at(tabSelected=1) if active else ""} workbookViewId="0">{pane}</sheetView></sheetViews>'
                f'<sheetFormatPr defaultRowHeight="15"/>{f"<cols>{cols}</cols>" if cols else ""}<sheetData>{rows}</sheetData>'
                + (f'<dataValidations count="{len(self.checks)}">{checks}</dataValidations>' if checks else "") + "</worksheet>")


def create(path, sheets, fill="#E6ECEF", symbol="$"):
    n = range(1, len(sheets) + 1)
    parts = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in n) + "</Types>",
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="{NS}" xmlns:r="{REL}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'
            + "".join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>' for i, s in enumerate(sheets, 1)) + '</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>',
        "xl/_rels/workbook.xml.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PKG}">'
            + "".join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in n)
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": _styles(fill, symbol)}
    for i, s in enumerate(sheets, 1):
        parts[f"xl/worksheets/sheet{i}.xml"] = s.xml(active=i == 1)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in parts.items():
            z.writestr(name, body)


# ---------------------------------------------------------------- reading

def _sheet_files(z):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for s in wb.find(Q + "sheets"):
        t = rels[s.get("{%s}id" % REL)]
        out[s.get("name")] = t.lstrip("/") if t.startswith("/") else "xl/" + t
    return out


def _date_styles(z):
    if "xl/styles.xml" not in z.namelist():
        return set()
    root = ET.fromstring(z.read("xl/styles.xml"))
    custom = {}
    for n in root.iter(Q + "numFmt"):
        code = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", n.get("formatCode", ""))
        custom[int(n.get("numFmtId"))] = bool(re.search(r"[yd]", code, re.I))
    out = set()
    xfs = root.find(Q + "cellXfs")
    for i, xf in enumerate(xfs if xfs is not None else []):
        fid = int(xf.get("numFmtId", 0))
        if 14 <= fid <= 17 or fid == 22 or custom.get(fid):
            out.add(i)
    return out


def _shared(z):
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    return ["".join(t.text or "" for t in si.iter(Q + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]


def _text(c, shared, dates):
    t, v = c.get("t", "n"), c.find(Q + "v")
    if t == "inlineStr":
        return "".join(x.text or "" for x in c.iter(Q + "t"))
    if v is None or v.text is None:
        return ""
    if t == "s":
        return shared[int(v.text)]
    if t == "b":
        return "Yes" if v.text == "1" else "No"
    if t in ("str", "e"):
        return v.text
    x = float(v.text)
    if int(c.get("s", 0)) in dates and x > 0:
        return (EPOCH + timedelta(days=int(x))).isoformat()
    return str(int(x)) if x == int(x) else repr(x)


def read(path, names):
    out = {}
    with zipfile.ZipFile(path) as z:
        files, shared, dates = _sheet_files(z), _shared(z), _date_styles(z)
        for name in names:
            if name not in files:
                out[name] = []
                continue
            grid = []
            for row in ET.fromstring(z.read(files[name])).iter(Q + "row"):
                cells = {}
                for c in row.iter(Q + "c"):
                    cells[number(re.match(r"[A-Z]+", c.get("r")).group())] = _text(c, shared, dates)
                r = int(row.get("r"))
                while len(grid) < r:
                    grid.append([])
                grid[r - 1] = [cells.get(i, "") for i in range(1, max(cells, default=0) + 1)]
            while grid and not any(grid[-1]):
                grid.pop()
            out[name] = grid
    return out


# ---------------------------------------------------------------- editing

@contextmanager
def _lock(path):
    lock = path + ".assistant-lock"
    for _ in range(40):
        try:
            os.mkdir(lock)
            break
        except FileExistsError:
            if time.time() - os.path.getmtime(lock) > 60:
                try:
                    os.rmdir(lock)
                except OSError:
                    pass
            time.sleep(0.25)
    else:
        raise UserError("The tracker is busy: another task is writing to it. Try again in a minute.")
    try:
        yield
    finally:
        os.rmdir(lock)


def edit(path, sheet, plan):
    """plan(grid) -> {(row, column number): value}. Read, decide and write happen under one lock."""
    folder, base = os.path.split(os.path.abspath(path))
    if os.path.exists(os.path.join(folder, "~$" + base)) or os.path.exists(os.path.join(folder, "~$" + base[2:])):
        raise UserError("The tracker is open in Excel, so nothing was saved. Close it, then try again.")
    with _lock(path):
        before = os.stat(path)
        grid = read(path, [sheet])[sheet]
        if not grid:
            raise UserError(f"The tracker has no '{sheet}' tab.")
        changes = plan(grid)
        if not changes:
            return
        with zipfile.ZipFile(path) as z:
            target = _sheet_files(z)[sheet]
            xml = z.read(target).decode("utf-8")
            for prefix, uri in re.findall(r'xmlns:(\w+)="([^"]+)"', xml[:4000]):
                if not re.fullmatch(r"ns\d+", prefix):
                    ET.register_namespace(prefix, uri)
            ET.register_namespace("", NS)
            m = re.search(r"<sheetData\s*/>|<sheetData[^>]*>.*?</sheetData>", xml, re.S)
            decl = " ".join(sorted(set(re.findall(r'xmlns(?::\w+)?="[^"]+"', xml[:4000]))))
            data = ET.fromstring(f"<wrap {decl}>{m.group(0)}</wrap>")[0]
            col_style = {}
            for c in re.finditer(r"<col\s[^>]*?/>", xml[:m.start()]):
                a = dict(re.findall(r'(\w+)="([^"]*)"', c.group(0)))
                if "style" in a:
                    for i in range(int(a["min"]), min(int(a["max"]), 200) + 1):
                        col_style[i] = a["style"]
            rows = {int(r.get("r")): r for r in data}
            for (r, c), v in changes.items():
                row = rows.get(r)
                if row is None:
                    row = ET.Element(Q + "row", {"r": str(r)})
                    data.insert(sum(1 for x in rows if x < r), row)
                    rows[r] = row
                ref = f"{letters(c)}{r}"
                pos, old = len(row), None
                for i, cell in enumerate(row):
                    n = number(re.match(r"[A-Z]+", cell.get("r")).group())
                    if n == c:
                        pos, old = i, cell
                        break
                    if n > c:
                        pos = i
                        break
                style = old.get("s") if old is not None and old.get("s") else col_style.get(c)
                new = cell_xml(ref, v, style, formulas=False)
                if old is not None:
                    row.remove(old)
                if new:
                    row.insert(pos, ET.fromstring(new.replace("<c ", f'<c xmlns="{NS}" ', 1)))
                row.attrib.pop("spans", None)
            body = ET.tostring(data, encoding="unicode")
            xml = xml[:m.start()] + body + xml[m.end():]
            xml = re.sub(r"<dimension [^>]*/>", "", xml, count=1)
            tmp = path + ".tmp"
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
                for item in z.infolist():
                    out.writestr(item, xml.encode("utf-8") if item.filename == target else z.read(item.filename))
        now = os.stat(path)
        if (now.st_mtime_ns, now.st_size) != (before.st_mtime_ns, before.st_size):
            os.remove(tmp)
            raise UserError("Someone else changed the tracker at the same moment, so nothing was saved. Try again.")
        os.replace(tmp, path)
