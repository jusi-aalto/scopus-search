#!/usr/bin/env python3
"""Scopus search via pybliometrics. Prints JSON to stdout or saves to file."""

import argparse
import json
import os
import sys
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("search")

import pybliometrics
pybliometrics.init()
from pybliometrics.scopus import ScopusSearch

FIELDS = ("eid", "doi", "title", "creator", "publicationName", "coverDate",
          "citedby_count", "author_names", "author_ids", "afid", "affilname",
          "affiliation_city", "affiliation_country", "subtypeDescription",
          "description", "authkeywords", "volume", "issueIdentifier", "pageRange",
          "issn", "source_id", "openaccess", "fund_sponsor")


def serialize(doc):
    fields = {}
    for attr in FIELDS:
        val = getattr(doc, attr, None)
        if val is not None:
            fields[attr] = val
    return fields


def do_search(query):
    for subscriber in (True, False):
        try:
            return ScopusSearch(query, subscriber=subscriber)
        except Exception as e:
            if "authorized" in str(e).lower() and subscriber:
                logger.warning("COMPLETE not authorized, falling back to STANDARD")
                continue
            raise


def main():
    parser = argparse.ArgumentParser(description="Scopus search")
    parser.add_argument("--query", required=True)
    parser.add_argument("--max-results", type=int, default=10,
                        help="Max results (default: 10, 0 = all)")
    parser.add_argument("--output-dir",
                        help="Save results to this directory instead of stdout")
    args = parser.parse_args()

    try:
        search = do_search(args.query)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)

    total = search.get_results_size()
    results = []
    if search.results:
        limit = args.max_results if args.max_results > 0 else len(search.results)
        for doc in search.results[:limit]:
            results.append(serialize(doc))

    output = {"query": args.query, "total_results": total,
              "returned": len(results), "results": results}

    if args.output_dir:
        os.makedirs(args.output_dir, exist_ok=True)
        with open(os.path.join(args.output_dir, "scopus_results.json"), "w",
                  encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        meta = {"query": args.query, "timestamp": datetime.now(timezone.utc).isoformat(),
                "total_scopus_results": total, "retrieved": len(results)}
        with open(os.path.join(args.output_dir, "search_metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
        print(json.dumps({"status": "complete", "retrieved": len(results),
                          "output_dir": args.output_dir}, indent=2))
    else:
        print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
