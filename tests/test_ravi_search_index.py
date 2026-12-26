"""Regression tests for pre-indexed Ravi knowledge and source-map search."""
from __future__ import annotations

import time

from app.ravi import knowledge


def test_ravi_preindexed_search_parity_and_speed():
    # Warm the one-time index cache.
    topics = knowledge.search_topics("torna teslimat haftalik plan")
    sources = knowledge.search_source("buildDeliveryPlanPayload")
    assert topics
    assert sources and sources[0]["path"] == "frontend/lib/delivery-plan.ts"

    # Body-snippet fallback search (non-symbol/non-path substring) must still find matching lines.
    body_hits = knowledge.search_source("Europe/Istanbul")
    assert body_hits and any(hit["matches"] for hit in body_hits)

    # Repeated queries should execute in milliseconds rather than re-normalizing ~4.6 MB of JSON.
    t0 = time.perf_counter()
    for _ in range(10):
        assert knowledge.search_topics("torna teslimat haftalik plan") == topics
        assert knowledge.search_source("buildDeliveryPlanPayload") == sources
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert elapsed_ms < 500, f"10x indexed Ravi queries took {elapsed_ms:.1f}ms"
