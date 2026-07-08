from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def gini(values: list[float]) -> float:
    values = sorted(v for v in values if v >= 0)
    if not values or sum(values) == 0:
        return 0.0
    n = len(values)
    return (2 * sum((i + 1) * v for i, v in enumerate(values))) / (n * sum(values)) - (n + 1) / n


def build_graph(edges: list[dict], threshold: int = 1) -> nx.DiGraph:
    graph = nx.DiGraph()
    for edge in edges:
        if int(edge["transition_count"]) < threshold:
            continue
        graph.add_edge(edge["origin_node_id"], edge["destination_node_id"], weight=float(edge["transition_weight"]))
    return graph


def main() -> None:
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    sequences = read_csv(PROCESSED / "cebu_itinerary_sequences.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")

    node_by_id = {row["node_id"]: row for row in nodes}
    node_source_presence: defaultdict[str, set[str]] = defaultdict(set)
    node_itinerary_presence: defaultdict[str, set[str]] = defaultdict(set)
    stop_counts: Counter[str] = Counter()
    for row in sequences:
        node_source_presence[row["node_id"]].add(row["source_id"])
        node_itinerary_presence[row["node_id"]].add(row["itinerary_id"])
        stop_counts[row["node_id"]] += 1

    max_sources = max((len(values) for values in node_source_presence.values()), default=1)
    max_itineraries = max((len(values) for values in node_itinerary_presence.values()), default=1)
    max_stops = max(stop_counts.values(), default=1)

    visibility_rows = []
    for node in nodes:
        node_id = node["node_id"]
        source_count = len(node_source_presence[node_id])
        itinerary_count = len(node_itinerary_presence[node_id])
        stop_count = stop_counts[node_id]
        score = (source_count / max_sources + itinerary_count / max_itineraries + stop_count / max_stops) / 3
        visibility_rows.append(
            {
                "node_id": node_id,
                "attraction": node["attraction"],
                "municipality": node["municipality"],
                "zone": node["zone"],
                "source_count": source_count,
                "itinerary_count": itinerary_count,
                "stop_count": stop_count,
                "visibility_score": round(score, 6),
            }
        )
    visibility_rows.sort(key=lambda row: float(row["visibility_score"]), reverse=True)
    write_csv(PROCESSED / "cebu_attraction_visibility_scores.csv", visibility_rows, ["node_id", "attraction", "municipality", "zone", "source_count", "itinerary_count", "stop_count", "visibility_score"])

    visibility_by_node = {row["node_id"]: float(row["visibility_score"]) for row in visibility_rows}
    edge_visibility_rows = []
    for edge in edges:
        origin_visibility = visibility_by_node.get(edge["origin_node_id"], 0.0)
        destination_visibility = visibility_by_node.get(edge["destination_node_id"], 0.0)
        edge_visibility_rows.append(
            {
                "origin": edge["origin"],
                "destination": edge["destination"],
                "transition_count": edge["transition_count"],
                "transition_probability": edge["transition_probability"],
                "mean_endpoint_visibility": round((origin_visibility + destination_visibility) / 2, 6),
                "source_diversity": edge["source_diversity"],
            }
        )
    edge_visibility_rows.sort(key=lambda row: float(row["mean_endpoint_visibility"]), reverse=True)
    write_csv(PROCESSED / "cebu_edge_visibility_diagnostics.csv", edge_visibility_rows, ["origin", "destination", "transition_count", "transition_probability", "mean_endpoint_visibility", "source_diversity"])

    observed_graph = build_graph(edges)
    observed_components = nx.number_weakly_connected_components(observed_graph)
    observed_density = nx.density(observed_graph)
    observed_out_counts = Counter(edge["origin_node_id"] for edge in edges)
    observed_in_counts = Counter(edge["destination_node_id"] for edge in edges)
    observed_degree_gini = gini([observed_out_counts[node["node_id"]] + observed_in_counts[node["node_id"]] for node in nodes])
    observed_same_zone = sum(1 for edge in edges if node_by_id[edge["origin_node_id"]]["zone"] == node_by_id[edge["destination_node_id"]]["zone"]) / len(edges)

    rng = random.Random(20260517)
    node_ids = [node["node_id"] for node in nodes]
    random_rows = []
    for iteration in range(500):
        random_edges = []
        used = set()
        while len(random_edges) < len(edges):
            origin = rng.choice(node_ids)
            destination = rng.choice(node_ids)
            if origin == destination or (origin, destination) in used:
                continue
            used.add((origin, destination))
            random_edges.append({"origin_node_id": origin, "destination_node_id": destination, "transition_count": 1, "transition_weight": 1.0})
        graph = build_graph(random_edges)
        out_counts = Counter(edge["origin_node_id"] for edge in random_edges)
        in_counts = Counter(edge["destination_node_id"] for edge in random_edges)
        random_rows.append(
            {
                "iteration": iteration + 1,
                "density": nx.density(graph),
                "weak_components": nx.number_weakly_connected_components(graph),
                "degree_gini": gini([out_counts[node_id] + in_counts[node_id] for node_id in node_ids]),
                "same_zone_share": sum(1 for edge in random_edges if node_by_id[edge["origin_node_id"]]["zone"] == node_by_id[edge["destination_node_id"]]["zone"]) / len(random_edges),
            }
        )
    write_csv(PROCESSED / "cebu_null_network_randomization.csv", random_rows, ["iteration", "density", "weak_components", "degree_gini", "same_zone_share"])

    def summarize_random(metric: str, observed: float) -> dict:
        values = sorted(float(row[metric]) for row in random_rows)
        mean = sum(values) / len(values)
        p05 = values[int(0.05 * (len(values) - 1))]
        p95 = values[int(0.95 * (len(values) - 1))]
        if observed >= mean:
            empirical_p = sum(1 for value in values if value >= observed) / len(values)
        else:
            empirical_p = sum(1 for value in values if value <= observed) / len(values)
        return {"metric": metric, "observed": round(observed, 6), "null_mean": round(mean, 6), "null_p05": round(p05, 6), "null_p95": round(p95, 6), "empirical_tail_p": round(empirical_p, 6)}

    null_summary_rows = [
        summarize_random("weak_components", observed_components),
        summarize_random("density", observed_density),
        summarize_random("degree_gini", observed_degree_gini),
        summarize_random("same_zone_share", observed_same_zone),
    ]
    write_csv(PROCESSED / "cebu_null_network_summary.csv", null_summary_rows, ["metric", "observed", "null_mean", "null_p05", "null_p95", "empirical_tail_p"])

    sparse_rows = []
    for threshold in [1, 2, 3, 4]:
        graph = build_graph(edges, threshold=threshold)
        retained_edges = [edge for edge in edges if int(edge["transition_count"]) >= threshold]
        if graph.number_of_nodes() == 0:
            density = 0.0
            weak_components = 0
        else:
            density = nx.density(graph)
            weak_components = nx.number_weakly_connected_components(graph)
        sparse_rows.append(
            {
                "minimum_transition_count": threshold,
                "retained_edges": len(retained_edges),
                "retained_edge_share": round(len(retained_edges) / len(edges), 6),
                "active_nodes": graph.number_of_nodes(),
                "density": round(density, 8),
                "weak_components": weak_components,
            }
        )
    write_csv(PROCESSED / "cebu_sparse_edge_sensitivity.csv", sparse_rows, ["minimum_transition_count", "retained_edges", "retained_edge_share", "active_nodes", "density", "weak_components"])

    # Five dimension scorecard, 0-1, for transparent pilot adequacy.
    same_zone_null = next(row for row in null_summary_rows if row["metric"] == "same_zone_share")
    degree_gini_null = next(row for row in null_summary_rows if row["metric"] == "degree_gini")
    source_diverse_edges = sum(1 for edge in edges if int(edge["source_diversity"]) >= 2) / len(edges)
    stability = read_csv(PROCESSED / "cebu_bootstrap_transition_stability.csv")
    stable_top_edges = sum(1 for row in stability if float(row["nonzero_share"]) >= 0.9) / len(stability)
    score_rows = [
        {
            "dimension": "spatial_coherence",
            "score": round(1.0 if float(same_zone_null["observed"]) > float(same_zone_null["null_p95"]) else 0.5, 3),
            "basis": "Observed same-zone edge share compared with random edge-assignment null model.",
        },
        {
            "dimension": "network_concentration",
            "score": round(1.0 if float(degree_gini_null["observed"]) > float(degree_gini_null["null_p95"]) else 0.5, 3),
            "basis": "Observed degree concentration compared with random edge-assignment null model.",
        },
        {
            "dimension": "source_diversity",
            "score": round(source_diverse_edges, 3),
            "basis": "Share of edges supported by at least two distinct sources.",
        },
        {
            "dimension": "bootstrap_stability",
            "score": round(stable_top_edges, 3),
            "basis": "Share of leading transitions appearing in at least 90% of bootstrap resamples.",
        },
        {
            "dimension": "external_validation",
            "score": 0.0,
            "basis": "No GPS, telecom, ticketing, or official observed sequence benchmark is available in the pilot.",
        },
    ]
    write_csv(PROCESSED / "cebu_representational_fidelity_scorecard.csv", score_rows, ["dimension", "score", "basis"])

    print(json.dumps({
        "visibility_rows": len(visibility_rows),
        "observed_same_zone_share": round(observed_same_zone, 6),
        "observed_degree_gini": round(observed_degree_gini, 6),
        "null_iterations": 500,
        "source_diverse_edge_share": round(source_diverse_edges, 6),
        "stable_top_edge_share": round(stable_top_edges, 6),
    }, indent=2))


if __name__ == "__main__":
    main()
