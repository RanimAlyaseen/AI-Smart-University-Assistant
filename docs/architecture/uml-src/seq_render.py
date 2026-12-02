"""Minimal UML sequence-diagram renderer: SVG output plus a PlantUML export of the same model.
The diagrams themselves are defined in sequences.py (editable source). Standard library only.
Step forms:
  ("call", a, b, text)      synchronous message; activates b
  ("async", a, b, text)     asynchronous message (open arrowhead)
  ("ret", a, b, text)       return (dashed); deactivates a
  ("self", a, text)         self call (activation nested)
  ("note", a, text)         note right of lifeline a
  ("alt", [(guard, steps), (guard, steps), ...])   ("opt", guard, steps)   ("loop", guard, steps)
  ("ref", a, b, text)       interaction use spanning lifelines a..b
"""
from xml.sax.saxutils import escape

STEREO = {"actor": None, "boundary": "boundary", "control": "control", "entity": "entity", "database": "database", "external": "external"}
COLW, TOP, STEP, FONT = 170, 92, 30, "DejaVu Sans, Helvetica, Arial, sans-serif"

class Seq:
    def __init__(self, sid, title, participants, steps, caption=""):
        self.sid, self.title, self.parts, self.steps, self.caption = sid, title, participants, steps, caption
        self.idx = {p[0]: i for i, p in enumerate(participants)}

    # ---------- layout ----------
    def x(self, p): return 70 + self.idx[p] * COLW + COLW // 2 - 40
    def render_svg(self):
        W = 70 + len(self.parts) * COLW + 200
        el, self.y = [], TOP + 40
        stack = {p[0]: [] for p in self.parts}         # activation start ys
        bars = []
        frames = []
        def width_of(text): return 6.4 * len(text)
        maxx = [0.0]                                   # PA-20: widen the canvas so no label is clipped
        def text(x, y, s, size=11, anchor="middle", weight="normal", style="normal", fill="#1F2933"):
            wd = width_of(s) * size / 11
            maxx[0] = max(maxx[0], x + (wd if anchor == "start" else wd / 2 if anchor == "middle" else 0))
            el.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" font-style="{style}" fill="{fill}" stroke="#FFFFFF" stroke-width="3" paint-order="stroke">{escape(s)}</text>')
        def arrow(x1, x2, y, dashed=False, open_=False):
            d = ' stroke-dasharray="6,4"' if dashed else ""
            el.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="#334E68" stroke-width="1.2"{d}/>')
            s = 1 if x2 > x1 else -1
            if dashed or open_:
                el.append(f'<polyline points="{x2 - 9*s:.1f},{y-5:.1f} {x2:.1f},{y:.1f} {x2 - 9*s:.1f},{y+5:.1f}" fill="none" stroke="#334E68" stroke-width="1.2"/>')
            else:
                el.append(f'<polygon points="{x2 - 9*s:.1f},{y-5:.1f} {x2:.1f},{y:.1f} {x2 - 9*s:.1f},{y+5:.1f}" fill="#334E68"/>')
        def act_off(p): return 5 * len(stack[p])
        def involved(steps):
            s = set()
            for st in steps:
                k = st[0]
                if k in ("call", "async", "ret", "ref"): s |= {st[1], st[2]}
                elif k in ("self", "note"): s.add(st[1])
                elif k == "alt":
                    for _, sub in st[1]: s |= involved(sub)
                elif k in ("opt", "loop"): s |= involved(st[2])
            return s
        def run(steps, depth):
            for st in steps:
                k = st[0]
                if k in ("call", "async"):
                    _, a, b, t = st
                    self.y += STEP
                    xa = self.x(a) + (5 if stack[a] else 0) * (1 if self.x(b) > self.x(a) else -1)
                    xb = self.x(b) - (5 if self.x(b) > self.x(a) else -5)
                    text((xa + xb) / 2, self.y - 5, t, 10.5)
                    arrow(xa, xb, self.y, open_=(k == "async"))
                    if k == "call": stack[b].append(self.y)
                elif k == "ret":
                    _, a, b, t = st
                    self.y += STEP
                    xa = self.x(a) + (-5 if self.x(b) < self.x(a) else 5)
                    xb = self.x(b) + (5 if stack[b] and self.x(b) < self.x(a) else (-5 if stack[b] else 0))
                    text((xa + xb) / 2, self.y - 5, t, 10.5, style="italic", fill="#486581")
                    arrow(xa, xb, self.y, dashed=True)
                    if stack[a]: bars.append((a, stack[a].pop(), self.y, len(stack[a])))
                elif k == "self":
                    _, a, t = st
                    self.y += STEP
                    x0 = self.x(a) + 5
                    el.append(f'<polyline points="{x0},{self.y-8} {x0+28},{self.y-8} {x0+28},{self.y+8} {x0+10},{self.y+8}" fill="none" stroke="#334E68" stroke-width="1.2"/>')
                    el.append(f'<polygon points="{x0+19},{self.y+3} {x0+10},{self.y+8} {x0+19},{self.y+13}" fill="#334E68"/>')
                    text(x0 + 34, self.y - 2, t, 10.5, anchor="start")
                    bars.append((a, self.y + 4, self.y + 18, len(stack[a]) + 1))
                    self.y += 8
                elif k == "note":
                    _, a, t = st
                    lines = t.split("\n"); h = 14 * len(lines) + 8; w = max(width_of(l) for l in lines) + 14
                    self.y += 12
                    x0 = self.x(a) + 12
                    el.append(f'<path d="M{x0},{self.y} h{w-8} l8,8 v{h-8} h{-w} z" fill="#FFF8DC" stroke="#B7950B" stroke-width="0.8"/>')
                    for i, l in enumerate(lines): text(x0 + 7, self.y + 15 + 14 * i, l, 10, anchor="start", fill="#5C4813")
                    self.y += h
                elif k == "ref":
                    _, a, b, t = st
                    self.y += 14
                    x1, x2 = sorted((self.x(a), self.x(b))); x1 -= 40; x2 += 40
                    el.append(f'<rect x="{x1}" y="{self.y}" width="{x2-x1}" height="30" fill="#FFFFFF" stroke="#334E68"/>')
                    el.append(f'<path d="M{x1},{self.y} h30 v10 l-6,6 h-24 z" fill="#E4E7EB" stroke="#334E68" stroke-width="0.8"/>')
                    text(x1 + 13, self.y + 12, "ref", 9, weight="bold"); text((x1 + x2) / 2, self.y + 20, t, 10.5)
                    self.y += 36
                elif k in ("alt", "opt", "loop"):
                    branches = st[1] if k == "alt" else [(st[1], st[2])]
                    ps = set()
                    for _, sub in branches: ps |= involved(sub)
                    xs = [self.x(p) for p in ps] or [self.x(self.parts[0][0])]
                    x1, x2 = min(xs) - 60 - 8 * depth, max(xs) + 70 + 8 * depth
                    self.y += 16; y0 = self.y; seps = []
                    snap = {p: list(v) for p, v in stack.items()}
                    for bi, (guard, sub) in enumerate(branches):
                        if bi:
                            self.y += 10; seps.append(self.y)
                            for p_ in stack: stack[p_] = list(snap[p_])      # each operand starts from the same activations
                        text(x1 + (58 if bi == 0 else 8), self.y + 13, f"[{guard}]", 10, anchor="start", weight="bold", fill="#7B341E")
                        self.y += 8
                        run(sub, depth + 1)      # a return inside an operand ends the activation in that operand only
                        self.y += 8
                    if k in ("opt", "loop"):
                        for p_ in stack: stack[p_] = list(snap[p_])          # an early return inside opt is an exit path only
                    self.y += 6
                    frames.append((k, x1, y0, x2, self.y, seps))
        run(self.steps, 0)
        for p, st in stack.items():
            while st: bars.append((p, st.pop(), self.y + 10, len(st)))
        H = self.y + 60
        W = max(W, int(maxx[0]) + 30)
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
               f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>']
        out.append(f'<text x="20" y="28" font-family="{FONT}" font-size="15" font-weight="bold" fill="#102A43">{escape(self.sid + " " + self.title)}</text>')
        if self.caption:
            out.append(f'<text x="20" y="46" font-family="{FONT}" font-size="10.5" fill="#486581">{escape(self.caption)}</text>')
        # lifelines and heads
        for pid, label, kind in self.parts:
            cx = self.x(pid)
            out.append(f'<line x1="{cx}" y1="{TOP+30}" x2="{cx}" y2="{H-30}" stroke="#9FB3C8" stroke-dasharray="4,4"/>')
            if kind == "actor":
                out.append(f'<circle cx="{cx}" cy="{TOP-22}" r="7" fill="none" stroke="#243B53" stroke-width="1.3"/>'
                           f'<line x1="{cx}" y1="{TOP-15}" x2="{cx}" y2="{TOP+2}" stroke="#243B53" stroke-width="1.3"/>'
                           f'<line x1="{cx-10}" y1="{TOP-9}" x2="{cx+10}" y2="{TOP-9}" stroke="#243B53" stroke-width="1.3"/>'
                           f'<line x1="{cx}" y1="{TOP+2}" x2="{cx-8}" y2="{TOP+13}" stroke="#243B53" stroke-width="1.3"/>'
                           f'<line x1="{cx}" y1="{TOP+2}" x2="{cx+8}" y2="{TOP+13}" stroke="#243B53" stroke-width="1.3"/>')
                out.append(f'<text x="{cx}" y="{TOP+27}" font-family="{FONT}" font-size="11" text-anchor="middle" font-weight="bold" fill="#102A43">{escape(label)}</text>')
            else:
                fill = {"database": "#E6F3F5", "external": "#FDEBEA", "boundary": "#E8EEF7", "control": "#FFF4E0", "entity": "#E5F2E7"}.get(kind, "#F0F4F8")
                lines = label.split("\n"); bw = max(COLW - 22, max(len(l) for l in lines) * 6.6 + 16)
                out.append(f'<rect x="{cx-bw/2}" y="{TOP-30}" width="{bw}" height="56" rx="4" fill="{fill}" stroke="#334E68"/>')
                out.append(f'<text x="{cx}" y="{TOP-16}" font-family="{FONT}" font-size="9" text-anchor="middle" fill="#486581">«{kind}»</text>')
                for i, l in enumerate(lines):
                    out.append(f'<text x="{cx}" y="{TOP-1+13*i}" font-family="{FONT}" font-size="11" text-anchor="middle" font-weight="bold" fill="#102A43">{escape(l)}</text>')
        for k, x1, y0, x2, y1, seps in frames:
            out.append(f'<rect x="{x1}" y="{y0}" width="{x2-x1}" height="{y1-y0}" fill="none" stroke="#7B8794" stroke-width="1"/>')
            out.append(f'<path d="M{x1},{y0} h46 v12 l-7,7 h-39 z" fill="#E4E7EB" stroke="#7B8794" stroke-width="0.8"/>')
            out.append(f'<text x="{x1+6}" y="{y0+13}" font-family="{FONT}" font-size="10" font-weight="bold" fill="#102A43">{k}</text>')
            for sy in seps:
                out.append(f'<line x1="{x1}" y1="{sy}" x2="{x2}" y2="{sy}" stroke="#7B8794" stroke-dasharray="6,4"/>')
        for p, a, b, lvl in bars:
            cx = self.x(p) - 5 + 5 * lvl
            out.append(f'<rect x="{cx}" y="{a}" width="10" height="{max(b - a, 8)}" fill="#D9E2EC" stroke="#334E68" stroke-width="0.8"/>')
        out += el
        out.append("</svg>")
        return "\n".join(out)

    # ---------- PlantUML export ----------
    def to_puml(self):
        kw = {"actor": "actor", "boundary": "boundary", "control": "control", "entity": "entity", "database": "database", "external": "participant"}
        L = ["@startuml", f"title {self.sid} {self.title}", "autoactivate on", "skinparam shadowing false"]
        for pid, label, kind in self.parts:
            L.append(f'{kw[kind]} "{label.replace(chr(10), "\\n")}" as {pid}')
        def run(steps, ind):
            pad = "  " * ind
            for st in steps:
                k = st[0]
                if k == "call": L.append(f"{pad}{st[1]} -> {st[2]} : {st[3]}")
                elif k == "async": L.append(f"{pad}{st[1]} ->> {st[2]} : {st[3]}")
                elif k == "ret": L.append(f"{pad}{st[1]} --> {st[2]} : {st[3]}")
                elif k == "self": L.append(f"{pad}{st[1]} -> {st[1]} : {st[2]}"); L.append(f"{pad}return")
                elif k == "note": L.append(f"{pad}note right of {st[1]} : {st[2].replace(chr(10), '\\n')}")
                elif k == "ref": L.append(f"{pad}ref over {st[1]}, {st[2]} : {st[3]}")
                elif k == "alt":
                    for i, (g, sub) in enumerate(st[1]):
                        L.append(f"{pad}{'alt' if i == 0 else 'else'} {g}"); run(sub, ind + 1)
                    L.append(f"{pad}end")
                elif k in ("opt", "loop"):
                    L.append(f"{pad}{k} {st[1]}"); run(st[2], ind + 1); L.append(f"{pad}end")
        run(self.steps, 0)
        L.append("@enduml")
        return "\n".join(L)
