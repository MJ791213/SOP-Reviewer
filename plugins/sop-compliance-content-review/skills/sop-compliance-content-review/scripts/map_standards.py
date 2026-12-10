#!/usr/bin/env python3
"""Decide which standards and regulations this SOP has to be measured against.

Usage:
    python3 map_standards.py --extract <dir>/extract.json --out <dir> \
        [--type risk-management] [--markets us,eu] [--product ivd|device] \
        [--class A|B|C|D|I|IIa|IIb|III] [--device-types all|none|ivd,sterile,...] \
        [--list-types] [--list-device-types]

Reads the topic signals the extractor produced, picks the SOP's subject from
assets/sop-type-map.json, and writes applicability.json:

  classification   the subject it chose, the runners-up, and how confident the
                   keyword evidence makes that choice. A low or ambiguous score
                   is reported as such - confirm the subject with the user
                   rather than reviewing an SOP against the wrong clauses.
  always           the requirement sets and ISO 13485 clauses that apply to
                   every controlled SOP whatever its subject.
  primary          the ISO 13485 clauses and requirement sets for the subject.
  conditional      the sets that apply only if a condition is true (US market,
                   EU IVD, electronic records, MDSAP, accredited laboratory).
                   Each carries its condition and its status: applies,
                   confirm or excluded. Nothing is treated as applying on a
                   guess; an inferred condition says what it was inferred from.
  guidance         the non-mandatory documents worth citing for this subject.
  watch_for        the defects this subject is known for.
  device_types     for each kind of device (IVD, active / electrical, software,
                   patient contact, sterile, implantable, reusable, combination):
                   what an SOP on this subject has to cover for it, and whether
                   the SOP mentions that kind of device at all. By default every
                   device type is listed, because a generic SOP is meant to work
                   for any of them; --device-types narrows it to the company's own.
  screen_plan      what screen_coverage.py will screen, set by set.

The markets, product type and class are the user's to confirm. Passing
--markets is better than letting them be inferred from what the SOP happens
to cite: an SOP that cites nothing is not an SOP with no markets.
"""
import argparse
import json
import os
import re
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPE_MAP = os.path.join(SKILL_DIR, "assets", "sop-type-map.json")
REQ_DIR = os.path.join(SKILL_DIR, "assets", "requirements")
DEVICE_MODULES = os.path.join(SKILL_DIR, "assets", "device-type-modules.json")

MARKET_SETS = {"us": "qmsr", "eu": "ivdr"}


def load_type_map():
    return json.load(open(TYPE_MAP))


def load_device_modules():
    return json.load(open(DEVICE_MODULES))


def device_type_coverage(extract, chosen_ids, wanted, modules):
    """What this SOP's subject owes each device type, and whether the SOP
    mentions that device type. A mention is not coverage: the reviewer judges."""
    text = " ".join((s.get("title") or "") + " " + (s.get("text") or "")
                    for s in extract.get("sections", [])).lower()
    out = []
    for m in modules["modules"]:
        if wanted is not None and m["id"] not in wanted:
            continue
        expectations = []
        for sid in chosen_ids:
            for e in m["by_subject"].get(sid, []):
                expectations.append({"subject": sid, "expectation": e})
        # A keyword matches from the start of a word: "implant" finds "implantable",
        # "esd" must not find "Tuesday".
        hits = sorted({k for k in m["keywords"]
                       if re.search(r"(?<![a-z0-9])" + re.escape(k), text)})
        if expectations:
            relevance = "relevant"
        elif chosen_ids and all(sid in m["usually_not_relevant_to"] for sid in chosen_ids):
            relevance = "usually not relevant"
        else:
            relevance = "no specific expectation listed"
        out.append({
            "id": m["id"], "name": m["name"], "applies_when": m["applies_when"],
            "relevance": relevance,
            "expectations": expectations,
            "mentioned_in_sop": bool(hits),
            "mentions": hits[:12],
            "standards": [{"designation": d, "for": w} for d, w in m["standards"]],
            "regulations": [{"reference": d, "for": w} for d, w in m["regulations"]],
            "note": m.get("note"),
        })
    return out


def infer_markets(extract):
    """Markets suggested by what the SOP cites. A suggestion, never a fact."""
    found = {}
    for c in extract.get("citations", []):
        cite = c["citation"].lower()
        if c["kind"] == "us_cfr" or "qmsr" in cite or "510(k)" in cite or "fda" in cite:
            found.setdefault("us", []).append(c["citation"])
        if c["kind"] in ("eu_legislation", "eu_shorthand") or "eudamed" in cite \
                or "notified body" in cite:
            found.setdefault("eu", []).append(c["citation"])
    return found


def infer_product(extract):
    blob = " ".join(s["text"] for s in extract.get("sections", [])).lower()
    ivd = sum(blob.count(k) for k in ("in vitro diagnostic", "ivd", "assay", "specimen",
                                      "reagent", "analyte", "clinical laboratory"))
    dev = sum(blob.count(k) for k in ("implant", "sterile barrier", "patient contact",
                                      "instrument panel"))
    if ivd > dev and ivd >= 2:
        return "ivd", "inferred from %d IVD-specific terms in the body" % ivd
    if dev > ivd and dev >= 2:
        return "device", "inferred from %d device-specific terms in the body" % dev
    return None, "could not be inferred from the text; confirm with the user"


def pick_types(extract, requested, type_map):
    by_id = {t["id"]: t for t in type_map["types"]}
    signals = extract.get("topic_signals", [])
    if requested:
        unknown = [r for r in requested if r not in by_id]
        if unknown:
            sys.exit("unknown --type %s\nknown types:\n  %s"
                     % (", ".join(unknown), "\n  ".join(sorted(by_id))))
        return {
            "chosen": requested,
            "source": "given by the user",
            "confidence": "given",
            "runners_up": [s for s in signals[:5] if s["type_id"] not in requested],
        }
    if not signals:
        return {"chosen": [], "source": "no keyword signal", "confidence": "none",
                "runners_up": []}
    top = signals[0]
    second = signals[1] if len(signals) > 1 else None
    confidence = "high"
    chosen = [top["type_id"]]
    if top["score"] < 6 or top["matched_count"] < 3:
        confidence = "low"
    if second and second["score"] >= top["score"] * 0.75:
        confidence = "ambiguous"
        chosen.append(second["type_id"])
    return {
        "chosen": chosen,
        "source": "keyword signal from the SOP text",
        "confidence": confidence,
        "runners_up": signals[1:5],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract")
    ap.add_argument("--out")
    ap.add_argument("--type", action="append", default=[],
                    help="SOP subject id from assets/sop-type-map.json; repeatable")
    ap.add_argument("--markets", default=None,
                    help="comma-separated: us, eu, other, none")
    ap.add_argument("--product", choices=["ivd", "device", "both"], default=None)
    ap.add_argument("--class", dest="device_class", default=None)
    ap.add_argument("--electronic-records", action="store_true",
                    help="the records this SOP creates are kept or signed electronically")
    ap.add_argument("--mdsap", action="store_true", help="the site is audited under MDSAP")
    ap.add_argument("--laboratory", action="store_true",
                    help="the SOP is for an accredited laboratory, not a manufacturer")
    ap.add_argument("--device-types", default="all",
                    help="comma-separated device types the SOP must work for; 'all' "
                         "(default: a generic SOP for any device company) or 'none'")
    ap.add_argument("--list-types", action="store_true")
    ap.add_argument("--list-device-types", action="store_true")
    args = ap.parse_args()

    type_map = load_type_map()
    if args.list_types:
        for t in type_map["types"]:
            print("%-34s %s" % (t["id"], t["name"]))
        return
    modules = load_device_modules()
    module_ids = [m["id"] for m in modules["modules"]]
    if args.list_device_types:
        for m in modules["modules"]:
            print("%-16s %s" % (m["id"], m["name"]))
        return
    dt = args.device_types.strip().lower()
    if dt == "all":
        wanted, dt_mode = None, "universal: every device type"
    elif dt in ("none", ""):
        wanted, dt_mode = [], "none"
    else:
        wanted = [d.strip() for d in dt.split(",") if d.strip()]
        unknown = [d for d in wanted if d not in module_ids]
        if unknown:
            sys.exit("unknown device type(s): %s\nknown: %s"
                     % (", ".join(unknown), ", ".join(module_ids)))
        dt_mode = "selected by the user"
    if not args.extract or not args.out:
        sys.exit("--extract and --out are required (or use --list-types)")

    extract = json.load(open(args.extract))
    by_id = {t["id"]: t for t in type_map["types"]}

    classification = pick_types(extract, args.type, type_map)
    chosen = [by_id[i] for i in classification["chosen"]]

    # --- markets and product -------------------------------------------------
    inferred_markets = infer_markets(extract)
    if args.markets is not None:
        markets = [m.strip().lower() for m in args.markets.split(",") if m.strip()]
        market_source = "given by the user"
    else:
        markets = sorted(inferred_markets)
        market_source = "inferred from the SOP's own citations" if markets else "unknown"
    if args.product:
        product, product_note = args.product, "given by the user"
    elif wanted is None:
        # A generic SOP has to work for devices and IVDs alike.
        product, product_note = "both", ("not given; the SOP is reviewed as a generic procedure "
                                         "for any device type, so device and IVD both apply")
    elif wanted:
        non_ivd = [d for d in wanted if d != "ivd"]
        product = "both" if ("ivd" in wanted and non_ivd) else ("ivd" if "ivd" in wanted
                                                                else "device")
        product_note = "from --device-types"
    else:
        product, product_note = infer_product(extract)

    # --- conditional sets ----------------------------------------------------
    conditional = []
    for cond in type_map["conditional_global"]:
        cid = cond["id"]
        status, basis = "confirm", None
        if cid == "qmsr":
            if "us" in markets:
                status = "applies"
                basis = market_source + (
                    "; citations: " + ", ".join(sorted(set(inferred_markets.get("us", [])))[:4])
                    if inferred_markets.get("us") else "")
            elif args.markets is not None:
                status, basis = "excluded", "the user did not list the US market"
        elif cid == "ivdr":
            if "eu" in markets and product in (None, "ivd", "both"):
                status = "applies"
                basis = market_source + (
                    "; citations: " + ", ".join(sorted(set(inferred_markets.get("eu", [])))[:4])
                    if inferred_markets.get("eu") else "")
            elif args.markets is not None and "eu" not in markets:
                status, basis = "excluded", "the user did not list the EU market"
            elif product == "device":
                status, basis = "excluded", "the product is a device, not an IVD: use MDR 2017/745"
        elif cid == "mdr":
            if "eu" in markets and product in ("device", "both"):
                status, basis = "applies", ("EU market and the product is a device, not an IVD"
                                            if product == "device" else
                                            "EU market; devices other than IVDs are in scope")
            elif product == "ivd":
                status, basis = "excluded", "the product is an IVD: IVDR applies instead"
        elif cid == "mdsap":
            status = "applies" if args.mdsap else "confirm"
        elif cid == "part11":
            status = "applies" if args.electronic_records else "confirm"
            if not args.electronic_records:
                basis = "no --electronic-records flag was given; ask whether the records " \
                        "this SOP creates are electronic and relied on as such"
        elif cid == "iso15189":
            status = "applies" if args.laboratory else "confirm"
        conditional.append({
            "id": cid,
            "set": cond.get("set"),
            "reference": cond.get("reference"),
            "condition": cond["condition"],
            "note": cond.get("note"),
            "status": status,
            "basis": basis,
        })

    # --- assemble the screen plan -------------------------------------------
    always = type_map["always"]
    plan = []
    iso_clauses = list(always["iso13485_clauses"])
    sets = list(always["requirement_sets"])
    for t in chosen:
        for c in t["iso13485_clauses"]:
            if c not in iso_clauses:
                iso_clauses.append(c)
        for s in t["requirement_sets"]:
            if s not in sets:
                sets.append(s)
    plan.append({"set_id": "iso13485-2016", "clauses": iso_clauses,
                 "why": "ISO 13485:2016 is the backbone for every SOP; these are the "
                        "always-applicable clauses plus the clauses for this subject."})
    for s in sets:
        plan.append({"set_id": s, "clauses": "all",
                     "why": "requirement set for this SOP's subject"})
    for cond in conditional:
        if cond["status"] == "applies" and cond["set"]:
            plan.append({"set_id": cond["set"], "clauses": "all",
                         "why": "conditional: " + cond["condition"]})

    available = {os.path.splitext(f)[0] for f in os.listdir(REQ_DIR) if f.endswith(".json")}
    missing_sets = [p["set_id"] for p in plan if p["set_id"] not in available]
    plan = [p for p in plan if p["set_id"] in available]

    out = {
        "sop": {
            "file": extract.get("file"),
            "doc_id": extract.get("document", {}).get("doc_id"),
            "revision": extract.get("document", {}).get("revision"),
            "title": extract.get("document", {}).get("title")
                     or extract.get("document", {}).get("header_title"),
        },
        "classification": {
            **classification,
            "chosen_names": [t["name"] for t in chosen],
        },
        "context": {
            "markets": markets,
            "markets_source": market_source,
            "markets_inferred_from_citations": inferred_markets,
            "product": product,
            "product_note": product_note,
            "device_class": args.device_class,
            "electronic_records": args.electronic_records,
            "mdsap": args.mdsap,
            "laboratory": args.laboratory,
        },
        "always": always,
        "primary": [
            {"type_id": t["id"], "name": t["name"],
             "iso13485_clauses": t["iso13485_clauses"],
             "requirement_sets": t["requirement_sets"],
             "guidance": t["guidance"],
             "watch_for": t["watch_for"]}
            for t in chosen
        ],
        "conditional": conditional,
        "device_types": {
            "mode": dt_mode,
            "universal_rule": modules["universal"],
            "modules": device_type_coverage(extract, classification["chosen"], wanted, modules),
            "note": ("'mentioned_in_sop' is a keyword hit, not coverage. For each relevant "
                     "device type, read the SOP against the expectations and report Covered, "
                     "Partly covered, Not covered or Not relevant."),
        },
        "screen_plan": plan,
        "notes": [],
    }
    if missing_sets:
        out["notes"].append("No requirement file exists for: %s. Those are covered by the "
                            "reference markdown instead - read it and judge by hand."
                            % ", ".join(sorted(set(missing_sets))))
    if classification["confidence"] in ("low", "none", "ambiguous"):
        out["notes"].append("The subject was not identified confidently (%s). Confirm the "
                            "subject with the user before reporting gaps, or re-run with "
                            "--type." % classification["confidence"])
    if args.markets is None:
        out["notes"].append("Markets were not given, so the US and EU sets were decided from "
                            "the SOP's own citations. An SOP that cites nothing is not an SOP "
                            "with no markets: confirm with the user.")

    os.makedirs(args.out, exist_ok=True)
    dest = os.path.join(args.out, "applicability.json")
    with open(dest, "w") as fh:
        json.dump(out, fh, indent=2)

    print("wrote %s" % dest)
    print("  subject: %s (%s, %s)" % (", ".join(out["classification"]["chosen_names"]) or "(none)",
                                      classification["source"], classification["confidence"]))
    print("  markets: %s (%s)   product: %s" % (", ".join(markets) or "unknown",
                                                market_source, product or "unknown"))
    for c in conditional:
        if c["status"] != "excluded":
            print("  %-9s %s" % (c["status"] + ":", c["id"]))
    print("  screen plan: %s" % ", ".join(
        "%s (%s)" % (p["set_id"], len(p["clauses"]) if isinstance(p["clauses"], list) else "all")
        for p in plan))
    dts = out["device_types"]["modules"]
    if dts:
        print("  device types (%s):" % dt_mode)
        for m in dts:
            print("    %-16s %-32s %d expectation(s); %s" % (
                m["id"], m["relevance"], len(m["expectations"]),
                "mentioned" if m["mentioned_in_sop"] else "not mentioned in the SOP"))
    for n in out["notes"]:
        print("  NOTE: %s" % n)


if __name__ == "__main__":
    main()
