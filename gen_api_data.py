#!/usr/bin/env python3
"""Build-time generator for assets/flet_api.json.

Generates the Flet API data shipped inside Code Zone IDE from the real
Flet 1.1.4 introspection references produced for the Code Zone Flet
reference books (the data was extracted by installing flet 1.1.4 plus its
official extension packages and introspecting the actual classes — it is
NOT a hand-written list).

Inputs (paths relative to the workspace, override with env vars):
  CZIDE_REF_CORE   core classes ref   (default: ../flet-classes-src/ref/core2.json)
  CZIDE_REF_EXT    extension ref      (default: ../flet-classes-src/ref/ext2.json)
  CZIDE_REF_ENUMS  enums ref          (default: ../flet-mobile-src/ref/enums.json)
  CZIDE_MOBILE_IDX mobile book index  (default: ../flet-mobile-src/parts/L32.html)
                   used to keep only the classes that exist in the mobile
                   edition (desktop/web-only classes removed).

Output: assets/flet_api.json next to this script.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(HERE)


def env_path(var, default_rel):
    return os.environ.get(var) or os.path.join(WORKSPACE, default_rel)


def clean_type(raw: str) -> str:
    """Turn introspection type strings into short readable type names."""
    if raw is None:
        return ""
    t = str(raw)
    t = re.sub(r"<class '([A-Za-z_][A-Za-z0-9_.]*)'>", lambda m: m.group(1).split(".")[-1], t)
    t = re.sub(r"<enum '([A-Za-z_][A-Za-z0-9_.]*)'>", lambda m: m.group(1).split(".")[-1], t)
    # strip long module paths: flet.controls.core.text_span.TextSpan -> TextSpan
    t = re.sub(r"\b(?:[a-z_][a-zA-Z0-9_]*\.)+([A-Z][A-Za-z0-9_]*)", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > 90:
        t = t[:87] + "..."
    return t


def clean_default(raw) -> str:
    if raw is None:
        return ""
    d = str(raw).strip()
    if d == "قيمة تُبنى تلقائيًا":  # "value built automatically" in the refs
        return "auto"
    d = re.sub(r"<([A-Za-z_][A-Za-z0-9_.]*)\.([A-Z][A-Za-z0-9_]*): '[^']*'>", r"\2", d)
    d = re.sub(r"\s+", " ", d)
    if len(d) > 60:
        d = d[:57] + "..."
    return d


def clean_doc(raw) -> str:
    if not raw:
        return ""
    d = re.sub(r"\s+", " ", str(raw)).strip()
    # drop sphinx role markup like :class:`...` keeping the name
    d = re.sub(r":\w+:`([^`]+)`", r"\1", d)
    if len(d) > 240:
        d = d[:237] + "..."
    return d


def starter_snippet(name: str, props: list) -> str:
    """A minimal, valid starter snippet for the class."""
    prop_names = {p["name"] for p in props}
    if "value" in prop_names:
        return f'ft.{name}(value="")'
    if "text" in prop_names:
        return f'ft.{name}(text="")'
    if "label" in prop_names:
        return f'ft.{name}(label="")'
    if "icon" in prop_names:
        return f"ft.{name}(icon=ft.Icons.ADD)"
    if "content" in prop_names:
        return f'ft.{name}(content=ft.Text("Content"))'
    if "controls" in prop_names:
        return f"ft.{name}(controls=[])"
    return f"ft.{name}()"


def main() -> int:
    core_path = env_path("CZIDE_REF_CORE", "flet-classes-src/ref/core2.json")
    ext_path = env_path("CZIDE_REF_EXT", "flet-classes-src/ref/ext2.json")
    enums_path = env_path("CZIDE_REF_ENUMS", "flet-mobile-src/ref/enums.json")
    mobile_idx = env_path("CZIDE_MOBILE_IDX", "flet-mobile-src/parts/L32.html")

    classes: dict = {}
    with open(core_path, encoding="utf-8") as f:
        classes.update(json.load(f))
    with open(ext_path, encoding="utf-8") as f:
        ext = json.load(f)
    for _pkg, pkg_classes in ext.items():
        for cname, cdata in pkg_classes.items():
            classes.setdefault(cname, cdata)
    total_all = len(classes)

    # Mobile filter: class names listed in the mobile edition's index.
    mobile_names = None
    if os.path.exists(mobile_idx):
        html = open(mobile_idx, encoding="utf-8").read()
        mobile_names = set(re.findall(r"<td[^>]*>([A-Z][A-Za-z0-9]+)</td>", html))
    if mobile_names:
        classes = {n: c for n, c in classes.items() if n in mobile_names}

    with open(enums_path, encoding="utf-8") as f:
        enums_raw = json.load(f)
    enums = {}
    for e in enums_raw:
        members = [m["name"] for m in e.get("members", [])]
        if members:
            enums[e["class"]] = members
    # Only keep enums that exist in the shipped (mobile) data set spirit:
    # enums.json already comes from the mobile edition refs.

    out_classes = {}
    for name in sorted(classes):
        c = classes[name]
        props = []
        for fld in c.get("own_fields", []):
            props.append(
                {
                    "name": fld.get("name", ""),
                    "type": clean_type(fld.get("type", "")),
                    "default": clean_default(fld.get("default", "")),
                }
            )
        methods = []
        for m in c.get("own_methods", []):
            sig = clean_type(m.get("sig", ""))
            sig = sig.replace("(self, ", "(").replace("(self)", "()")
            methods.append({"name": m.get("name", ""), "sig": sig})
        out_classes[name] = {
            "module": (c.get("module") or "").replace("flet.", "flet."),
            "bases": c.get("bases", []),
            "doc": clean_doc(c.get("doc", "")),
            "properties": props,
            "methods": methods,
            "snippet": starter_snippet(name, props),
        }

    data = {
        "meta": {
            "flet_version": "1.1.4",
            "class_count": len(out_classes),
            "class_count_all_platforms": total_all,
            "enum_count": len(enums),
            "source": "Introspected from the installed flet 1.1.4 package and its official extensions; filtered to the mobile class set.",
        },
        "classes": out_classes,
        "enums": enums,
    }

    out_path = os.path.join(HERE, "assets", "flet_api.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

    print(f"classes shipped: {len(out_classes)} (of {total_all} all-platform)")
    print(f"enums shipped: {len(enums)}")
    print(f"enum values total: {sum(len(v) for v in enums.values())}")
    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes)")
    text_cls = out_classes.get("Text")
    assert text_cls and any(p["name"] == "value" for p in text_cls["properties"]), "Text.value missing!"
    print("sanity: ft.Text has a 'value' property ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
