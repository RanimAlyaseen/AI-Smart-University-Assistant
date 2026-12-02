"""PA-20: readable diagrams in the DOCX. Wide diagrams (width/height > 1.45, where landscape gives a real gain) get their own landscape section
(heading + figure + caption) and are scaled to the landscape text area; tall ones are scaled to the portrait area.
Also sets a smaller inline-code font. Usage: python layout.py file.docx"""
import sys, copy, docx
from docx.shared import Cm, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

p = sys.argv[1]
d = docx.Document(p)
try:
    d.styles["Verbatim Char"].font.size = Pt(8.5)
except KeyError:
    pass
body = d.element.body
base = body.find(qn("w:sectPr"))

def sect(landscape):
    s = copy.deepcopy(base)
    for t in s.findall(qn("w:type")): s.remove(t)
    pg = s.find(qn("w:pgSz"))
    w, h = Cm(21.0), Cm(29.7)
    if landscape: w, h = h, w
    pg.set(qn("w:w"), str(int(w / 635))); pg.set(qn("w:h"), str(int(h / 635)))   # EMU -> twips
    if landscape: pg.set(qn("w:orient"), "landscape")
    elif pg.get(qn("w:orient")): del pg.attrib[qn("w:orient")]
    t = OxmlElement("w:type"); t.set(qn("w:val"), "nextPage"); s.insert(0, t)
    return s

def put_sect(el, landscape):
    if el.tag != qn("w:p"):                                   # a table: add an empty paragraph after it
        np_ = OxmlElement("w:p"); el.addnext(np_); el = np_
    pPr = el.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr"); el.insert(0, pPr)
    if pPr.find(qn("w:sectPr")) is not None: return
    pPr.append(sect(landscape))

def has_sect(el):
    return el is not None and el.tag == qn("w:p") and el.find(qn("w:pPr")) is not None and \
        el.find(qn("w:pPr")).find(qn("w:sectPr")) is not None

def style_of(el):
    ps = el.find(qn("w:pPr")) if el is not None and el.tag == qn("w:p") else None
    st = ps.find(qn("w:pStyle")) if ps is not None else None
    return st.get(qn("w:val")) if st is not None else ""

n_land = 0
for shp in d.inline_shapes:
    ar = shp.width / shp.height
    # find the paragraph that holds the image
    el = shp._inline
    while el.tag != qn("w:p"): el = el.getparent()
    if ar > 1.45:
        mw, mh = Cm(26.0), Cm(15.0)
        r = min(mw / shp.width, mh / shp.height)
        shp.width, shp.height = int(shp.width * r), int(shp.height * r)
        start = el.getprevious()
        start = start if start is not None and style_of(start).lower().startswith("heading") else el
        end = el.getnext()
        end = end if end is not None and "caption" in style_of(end).lower() else el
        prev = start.getprevious()
        if prev is not None and not has_sect(prev):
            put_sect(prev, False)
        put_sect(end, True)
        n_land += 1
    else:
        mw, mh = Cm(17.4), Cm(22.5)
        r = min(1.0, mw / shp.width, mh / shp.height)
        shp.width, shp.height = int(shp.width * r), int(shp.height * r)
d.save(p)
print(f"{p}: {n_land} landscape figure sections")
