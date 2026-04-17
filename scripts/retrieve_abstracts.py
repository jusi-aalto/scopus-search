#!/usr/bin/env python3
"""Batch-retrieve Scopus abstracts. Search → AbstractRetrieval per record → JSON."""

import argparse
import json
import os
import sys
import time
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("retrieve")

import pybliometrics
pybliometrics.init()
from pybliometrics.scopus import ScopusSearch, AbstractRetrieval


def serialize_value(value, max_depth=5, depth=0):
    if depth >= max_depth:
        return str(value) if value is not None else None
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        if hasattr(value, "_fields"):
            return {f: serialize_value(getattr(value, f, None), max_depth, depth + 1)
                    for f in value._fields}
        return [serialize_value(item, max_depth, depth + 1) for item in value]
    if isinstance(value, dict):
        return {k: serialize_value(v, max_depth, depth + 1) for k, v in value.items()}
    if hasattr(value, "_fields"):
        return {f: serialize_value(getattr(value, f, None), max_depth, depth + 1)
                for f in value._fields}
    if hasattr(value, "__dict__"):
        return {k: serialize_value(v, max_depth, depth + 1)
                for k, v in value.__dict__.items() if not k.startswith("_")}
    return str(value)


def object_to_dict(obj):
    if obj is None:
        return None
    result = {}
    for name in dir(obj):
        if name.startswith("_"):
            continue
        try:
            val = getattr(obj, name, None)
            if callable(val):
                continue
            result[name] = serialize_value(val)
        except Exception:
            continue
    return result


def retrieve_one(eid, view, max_retries=3):
    fallback_view = None
    for attempt in range(max_retries):
        current = fallback_view or view
        try:
            record = object_to_dict(AbstractRetrieval(eid, view=current))
            if fallback_view:
                record["_view_fallback"] = f"{view} -> {fallback_view}"
            return record
        except Exception as e:
            err = str(e)
            if "authorized" in err.lower() and not fallback_view and view != "META":
                logger.warning(f"{view} not authorized for {eid}, falling back to META")
                fallback_view = "META"
                continue
            if "429" in err or "rate" in err.lower():
                wait = 2 ** (attempt + 1)
                logger.warning(f"Rate limited on {eid}, waiting {wait}s")
                time.sleep(wait)
            elif attempt < max_retries - 1:
                time.sleep(attempt + 1)
            else:
                logger.error(f"Failed {eid}: {e}")
                return {"eid": eid, "_error": err}
    return {"eid": eid, "_error": "max retries exceeded"}


def main():
    parser = argparse.ArgumentParser(description="Batch-retrieve Scopus abstracts")
    parser.add_argument("--query", required=True)
    parser.add_argument("--view", default="META_ABS",
                        choices=["META", "META_ABS", "FULL", "REF"])
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-results", type=int, default=0, help="0 = all")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    # Search
    logger.info(f"Searching: {args.query}")
    search = None
    search_view = "COMPLETE"
    for subscriber in (True, False):
        try:
            search = ScopusSearch(args.query, subscriber=subscriber)
            search_view = "COMPLETE" if subscriber else "STANDARD"
            break
        except Exception as e:
            if "authorized" in str(e).lower() and subscriber:
                logger.warning("COMPLETE not authorized, falling back to STANDARD")
                continue
            logger.error(f"Search failed: {e}")
            sys.exit(1)

    total = search.get_results_size()
    logger.info(f"Found {total} results ({search_view})")

    if not search.results:
        with open(os.path.join(args.output_dir, "scopus_results.json"), "w") as f:
            json.dump([], f)
        sys.exit(0)

    eids = [d.eid for d in search.results if d.eid]
    if args.max_results > 0:
        eids = eids[:args.max_results]

    # Retrieve
    logger.info(f"Retrieving {len(eids)} records, view={args.view}")
    results, errors, fallbacks = [], [], 0
    t0 = time.time()

    for i, eid in enumerate(eids):
        logger.info(f"[{i+1}/{len(eids)}] {eid}")
        rec = retrieve_one(eid, args.view)
        if "_error" in rec:
            errors.append({"eid": eid, "error": rec["_error"]})
        if "_view_fallback" in rec:
            fallbacks += 1
        results.append(rec)
        if i < len(eids) - 1:
            time.sleep(0.25)

    elapsed = time.time() - t0

    # Save
    with open(os.path.join(args.output_dir, "scopus_results.json"), "w",
              encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)

    meta = {"query": args.query, "requested_view": args.view,
            "search_view": search_view,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_scopus_results": total, "retrieved": len(results),
            "errors": len(errors), "view_fallbacks": fallbacks,
            "error_details": errors or None, "elapsed_seconds": round(elapsed, 1)}
    with open(os.path.join(args.output_dir, "search_metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)

    logger.info(f"Done. {len(results)} records → {args.output_dir}")
    print(json.dumps({"status": "complete", "retrieved": len(results),
                      "errors": len(errors), "view_fallbacks": fallbacks,
                      "output_dir": args.output_dir,
                      "elapsed_seconds": round(elapsed, 1)}, indent=2))


if __name__ == "__main__":
    main()
