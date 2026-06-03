"""Tests for clustering primitives."""

from __future__ import annotations

from workflow_mutation.primitives.clustering import (
    dbscan,
    induce_canonical_template,
    jaccard_distance,
    peer_consensus_score,
)


def test_jaccard_extremes():
    assert jaccard_distance(set(), set()) == 0.0
    assert jaccard_distance({"a"}, {"b"}) == 1.0
    assert jaccard_distance({"a", "b"}, {"a", "b"}) == 0.0


def test_dbscan_clusters_close_points():
    items = [{"a"}, {"a", "b"}, {"x"}, {"x", "y"}]
    labels = dbscan(items, distance=jaccard_distance, eps=0.6, min_pts=2)
    # Pairs (0,1) and (2,3) should be in different clusters
    assert labels[0] == labels[1]
    assert labels[2] == labels[3]
    assert labels[0] != labels[2]


def test_induce_canonical_template_lcs():
    seqs = [["a", "b", "c", "d"], ["a", "x", "b", "d"], ["a", "b", "y", "d"]]
    canonical = induce_canonical_template(seqs)
    assert canonical == ["a", "b", "d"]


def test_peer_consensus_high_when_similar():
    base = ["x", "y", "z"]
    score = peer_consensus_score([base, base, base], base)
    assert score == 1.0


def test_peer_consensus_low_when_different():
    score = peer_consensus_score(
        [["a", "b"], ["c", "d"], ["e", "f"]], ["x", "y", "z"]
    )
    assert score < 0.3
