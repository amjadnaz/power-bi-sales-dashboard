"""Helpers that turn a few arguments into the JSON Power BI uses for visuals."""

import json
import itertools

INK, TEAL, SOFT, RED, MUTE, BG = "#1B2A41", "#1F7A8C", "#A9CCD6", "#D1495B", "#66738A", "#F3F6FA"
AMB = "#E0A458"
_i = itertools.count(1)  # gives every visual and filter its own name


def L(v):
    """Turn a Python value into a Power BI literal."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def col(c):
    """A solid colour."""
    return {"solid": {"color": L(c)}}


def P(**k):
    """Wrap properties the way Power BI expects."""
    return [{"properties": k}]


F = "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
FB = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif"


def vc(title=None, sub=None, bg=True, size=11, center=False):
    """Frame of a visual: title, subtitle, background, border and padding."""
    al = dict(alignment=L("center")) if center else {}
    o = {
        "background": P(show=L(bg), **({"color": col("#FFFFFF"), "transparency": L(0.0)} if bg else {})),
        "border": P(show=L(bg), **({"color": col("#DDE4EC"), "radius": L(8.0)} if bg else {})),
        "visualHeader": P(show=L(False)),
        "title": P(show=L(False)),
        "dropShadow": P(show=L(False)),
    }
    if title:
        o["title"] = P(
            show=L(True),
            text=L(title),
            fontColor=col(INK),
            fontSize=L(float(size)),
            fontFamily=L(FB),
            titleWrap=L(True),
            **al,
        )
    if sub:
        o["subTitle"] = P(
            show=L(True), text=L(sub), fontColor=col(MUTE), fontSize=L(9.0), titleWrap=L(True), **al
        )
    if bg:
        o["padding"] = P(top=L(8.0), bottom=L(8.0), left=L(12.0), right=L(12.0))
    return o


class Qy:
    """Collects the fields a visual needs and gives each table a short alias."""

    def __init__(s):
        s.fr = {}
        s.sel = []
        s.names = {}

    def src(s, t):
        if t not in s.fr:
            s.fr[t] = "t%d" % len(s.fr)
        return s.fr[t]

    def expr(s, f):
        t, c = f.split(".", 1)
        k = "Measure" if t == "_measures" else "Column"
        return {k: {"Expression": {"SourceRef": {"Source": s.src(t)}}, "Property": c}}

    def add(s, f, label=None):
        if not any(x["Name"] == f for x in s.sel):
            s.sel.append({**s.expr(f), "Name": f, "NativeReferenceName": label or f.split(".")[1]})
        if label:
            s.names[f] = label
        return {"queryRef": f}


def ent(f):
    """Refer to "table.field" by table name."""
    t, c = f.split(".", 1)
    return {
        ("Measure" if t == "_measures" else "Column"): {
            "Expression": {"SourceRef": {"Entity": t}},
            "Property": c,
        }
    }


def fsrc(f, a="f"):
    """Refer to "table.field" by alias, for use inside a filter."""
    t, c = f.split(".", 1)
    return {
        ("Measure" if t == "_measures" else "Column"): {
            "Expression": {"SourceRef": {"Source": a}},
            "Property": c,
        }
    }


def flt(f, cond, typ="Advanced"):
    """A hidden filter on one visual."""
    return {
        "name": "flt%04d" % next(_i),
        "expression": ent(f),
        "filter": {
            "Version": 2,
            "From": [{"Name": "f", "Entity": f.split(".")[0], "Type": 0}],
            "Where": [{"Condition": cond(fsrc(f))}],
        },
        "type": typ,
        "howCreated": 1,
        "isHiddenInViewMode": True,
    }


# Keep only rows where the field has a value.
notblank = lambda f: flt(
    f,
    lambda e: {
        "Not": {
            "Expression": {
                "Comparison": {"ComparisonKind": 0, "Left": e, "Right": {"Literal": {"Value": "null"}}}
            }
        }
    },
)
# Keep only rows where the field is at most n.
le = lambda f, n: flt(
    f, lambda e: {"Comparison": {"ComparisonKind": 4, "Left": e, "Right": {"Literal": {"Value": f"{n}L"}}}}
)


def visual(x, y, w, h, vt, roles, objects=None, vco=None, sort=None, filters=(), z=None, extra=None):
    """Build any visual. `roles` maps a slot such as Category or Y to "table.field" names."""
    n = "v%018d" % next(_i)
    q = Qy()
    proj = {}
    for r, fs in roles.items():
        proj[r] = [
            {
                **q.add(*(f if isinstance(f, tuple) else (f,))),
                **({"active": True} if r in ("Category", "Series", "Rows") else {}),
            }
            for f in fs
        ]
    sv = {"visualType": vt, "drillFilterOtherVisuals": True}
    if roles:
        pq = {"Version": 2, "From": [], "Select": q.sel}
        if sort:
            pq["OrderBy"] = [{"Direction": sort[1], "Expression": q.expr(sort[0])}]
        pq["From"] = [{"Name": a, "Entity": t, "Type": 0} for t, a in q.fr.items()]
        sv.update(projections=proj, prototypeQuery=pq)
        if q.names:
            sv["columnProperties"] = {k: {"displayName": v} for k, v in q.names.items()}
    if objects:
        sv["objects"] = objects
    sv["vcObjects"] = vco or vc()
    if extra:
        sv.update(extra)
    pos = dict(x=x, y=y, z=z or next(_i) * 10, width=w, height=h, tabOrder=next(_i) * 10)
    return {
        "x": x,
        "y": y,
        "z": pos["z"],
        "width": w,
        "height": h,
        "config": json.dumps({"name": n, "layouts": [{"id": 0, "position": pos}], "singleVisual": sv}),
        "filters": json.dumps(list(filters)),
        "tabOrder": pos["tabOrder"],
    }


def card(x, y, w, h, m, title, sub, color=INK, units=None, prec=None):
    """One big number with a title and a subtitle."""
    lab = dict(color=col(color), fontSize=L(24.0), fontFamily=L(FB))
    if units is not None:
        lab["labelDisplayUnits"] = L(float(units))
    if prec is not None:
        lab["labelPrecision"] = L(prec)
    return visual(
        x,
        y,
        w,
        h,
        "card",
        {"Values": [m]},
        {"labels": P(**lab), "categoryLabels": P(show=L(False))},
        vc(title, sub, size=10, center=True),
    )


def text(x, y, w, h, paras, bg=False, color=None):
    """A text box. Each run is (text, size, colour, bold)."""
    ps = [
        {
            "textRuns": [
                {"value": t, "textStyle": dict(fontFamily=FB if b else F, fontSize=f"{s}pt", color=c)}
                for t, s, c, b in p
            ]
        }
        for p in paras
    ]
    v = vc(bg=bool(bg))
    if color:
        v["background"] = P(show=L(True), color=col(color), transparency=L(0.0))
        v["border"] = P(show=L(False))
    return visual(x, y, w, h, "textbox", {}, {"general": [{"properties": {"paragraphs": ps}}]}, v)


AX = dict(labelColor=col(MUTE), fontSize=L(9.0))


def axes(cat=True, val=True, grid=False, **k):
    """Shared axis settings."""
    return {
        "categoryAxis": P(show=L(cat), showAxisTitle=L(False), **AX, **k),
        "valueAxis": P(
            show=L(val),
            showAxisTitle=L(False),
            gridlineShow=L(grid),
            **AX,
            **({"gridlineColor": col("#E6EBF1")} if grid else {}),
        ),
    }


def lab(show=True, prec=None, units=None, c=INK, outside=False):
    """Data label settings. outside=True keeps bar labels off the bars, where dark text is hard to read."""
    d = dict(show=L(show), color=col(c), fontSize=L(9.0))
    if units is not None:
        d["labelDisplayUnits"] = L(float(units))
    if prec is not None:
        d["labelPrecision"] = L(prec)
    if outside:
        d["labelPosition"] = L("OutsideEnd")
    return P(**d)


def fill(*pairs):
    """Colours. Each pair is (field, colour). None means the default."""
    r = []
    for ref, c in pairs:
        r.append({"properties": {"fill": col(c)}, **({"selector": {"metadata": ref}} if ref else {})})
    return r


def slicer(x, y, w, h, f, title):
    """A dropdown filter that leaves out the blank option."""
    return visual(
        x,
        y,
        w,
        h,
        "slicer",
        {"Values": [f]},
        {
            "data": P(mode=L("Dropdown")),
            "header": P(show=L(False)),
            "items": P(fontColor=col(INK), textSize=L(10.0)),
        },
        vc(title, size=9),
        filters=[notblank(f)],
    )
