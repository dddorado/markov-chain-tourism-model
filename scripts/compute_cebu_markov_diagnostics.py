from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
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
    weighted_sum = sum((i + 1) * value for i, value in enumerate(values))
    return (2 * weighted_sum) / (n * sum(values)) - (n + 1) / n


def entropy(values: list[float]) -> float:
    return -sum(value * math.log(value) for value in values if value > 0)


def main() -> None:
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")
    roles = read_csv(PROCESSED / "cebu_node_roles.csv")

    node_by_id = {row["node_id"]: row for row in nodes}
    node_ids = [row["node_id"] for row in nodes]
    outgoing = defaultdict(list)
    incoming = defaultdict(list)

    graph = nx.DiGraph()
    for node in nodes:
        graph.add_node(node["node_id"], **node)

    for edge in edges:
        origin = edge["origin_node_id"]
        destination = edge["destination_node_id"]
        probability = float(edge["transition_probability"])
        weight = float(edge["transition_weight"])
        outgoing[origin].append(probability)
        incoming[destination].append(weight)
        graph.add_edge(origin, destination, probability=probability, weight=weight)

    # Stationary distribution with zero-outdegree nodes represented as self-retaining states.
    transition = []
    edge_prob = {(edge["origin_node_id"], edge["destination_node_id"]): float(edge["transition_probability"]) for edge in edges}
    for origin in node_ids:
        row = []
        has_outgoing = any(key[0] == origin for key in edge_prob)
        for destination in node_ids:
            if has_outgoing:
                row.append(edge_prob.get((origin, destination), 0.0))
            else:
                row.append(1.0 if origin == destination else 0.0)
        transition.append(row)

    stationary = [1 / len(node_ids)] * len(node_ids)
    for _ in range(1000):
        updated = [0.0] * len(node_ids)
        for i, row in enumerate(transition):
            for j, probability in enumerate(row):
                updated[j] += stationary[i] * probability
        delta = max(abs(updated[i] - stationary[i]) for i in range(len(node_ids)))
        stationary = updated
        if delta < 1e-12:
            break

    stationary_rows = []
    for node_id, value in sorted(zip(node_ids, stationary), key=lambda item: item[1], reverse=True):
        node = node_by_id[node_id]
        stationary_rows.append(
            {
                "node_id": node_id,
                "attraction": node["attraction"],
                "municipality": node["municipality"],
                "zone": node["zone"],
                "stationary_probability": round(value, 8),
            }
        )
    write_csv(
        PROCESSED / "cebu_stationary_distribution.csv",
        stationary_rows,
        ["node_id", "attraction", "municipality", "zone", "stationary_probability"],
    )

    origin_rows = []
    for node in nodes:
        node_id = node["node_id"]
        probs = outgoing[node_id]
        out_entropy = entropy(probs)
        max_entropy = math.log(len(probs)) if len(probs) > 1 else 0.0
        normalized_entropy = out_entropy / max_entropy if max_entropy else 0.0
        origin_rows.append(
            {
                "node_id": node_id,
                "attraction": node["attraction"],
                "municipality": node["municipality"],
                "zone": node["zone"],
                "out_degree": len(probs),
                "top_transition_probability": round(max(probs), 6) if probs else 0.0,
                "outgoing_entropy": round(out_entropy, 6),
                "normalized_outgoing_entropy": round(normalized_entropy, 6),
                "outgoing_probability_gini": round(gini(probs), 6),
            }
        )
    origin_rows.sort(key=lambda row: (float(row["top_transition_probability"]), -float(row["normalized_outgoing_entropy"])), reverse=True)
    write_csv(
        PROCESSED / "cebu_origin_transition_diagnostics.csv",
        origin_rows,
        ["node_id", "attraction", "municipality", "zone", "out_degree", "top_transition_probability", "outgoing_entropy", "normalized_outgoing_entropy", "outgoing_probability_gini"],
    )

    zone_in = defaultdict(float)
    zone_out = defaultdict(float)
    municipality_in = defaultdict(float)
    municipality_out = defaultdict(float)
    total_weight = 0.0
    for edge in edges:
        origin = node_by_id[edge["origin_node_id"]]
        destination = node_by_id[edge["destination_node_id"]]
        weight = float(edge["transition_weight"])
        total_weight += weight
        zone_out[origin["zone"]] += weight
        zone_in[destination["zone"]] += weight
        municipality_out[origin["municipality"]] += weight
        municipality_in[destination["municipality"]] += weight

    zone_rows = []
    for zone in sorted(set(zone_in) | set(zone_out)):
        zone_rows.append(
            {
                "zone": zone,
                "weighted_in": round(zone_in[zone], 4),
                "weighted_out": round(zone_out[zone], 4),
                "total_activity_weight": round(zone_in[zone] + zone_out[zone], 4),
                "share_of_total_edge_weight": round((zone_in[zone] + zone_out[zone]) / (2 * total_weight), 6) if total_weight else 0.0,
            }
        )
    zone_rows.sort(key=lambda row: float(row["total_activity_weight"]), reverse=True)
    write_csv(PROCESSED / "cebu_zone_concentration.csv", zone_rows, ["zone", "weighted_in", "weighted_out", "total_activity_weight", "share_of_total_edge_weight"])

    municipality_rows = []
    for municipality in sorted(set(municipality_in) | set(municipality_out)):
        municipality_rows.append(
            {
                "municipality": municipality,
                "weighted_in": round(municipality_in[municipality], 4),
                "weighted_out": round(municipality_out[municipality], 4),
                "total_activity_weight": round(municipality_in[municipality] + municipality_out[municipality], 4),
                "share_of_total_edge_weight": round((municipality_in[municipality] + municipality_out[municipality]) / (2 * total_weight), 6) if total_weight else 0.0,
            }
        )
    municipality_rows.sort(key=lambda row: float(row["total_activity_weight"]), reverse=True)
    write_csv(PROCESSED / "cebu_municipality_concentration.csv", municipality_rows, ["municipality", "weighted_in", "weighted_out", "total_activity_weight", "share_of_total_edge_weight"])

    role_counts = defaultdict(int)
    for row in roles:
        role_counts[row["provisional_role"]] += 1
    role_rows = [{"provisional_role": role, "node_count": count} for role, count in sorted(role_counts.items(), key=lambda item: item[1], reverse=True)]
    write_csv(PROCESSED / "cebu_role_summary.csv", role_rows, ["provisional_role", "node_count"])

    zone_shares = [float(row["share_of_total_edge_weight"]) for row in zone_rows]
    municipality_shares = [float(row["share_of_total_edge_weight"]) for row in municipality_rows]
    summary = {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "strongly_connected_components": nx.number_strongly_connected_components(graph),
        "weakly_connected_components": nx.number_weakly_connected_components(graph),
        "density": round(nx.density(graph), 8),
        "total_transition_weight": round(total_weight, 4),
        "zone_hhi": round(sum(share**2 for share in zone_shares), 8),
        "municipality_hhi": round(sum(share**2 for share in municipality_shares), 8),
        "zone_gini": round(gini(zone_shares), 8),
        "municipality_gini": round(gini(municipality_shares), 8),
        "top_stationary_node": stationary_rows[0]["attraction"] if stationary_rows else None,
        "top_stationary_probability": stationary_rows[0]["stationary_probability"] if stationary_rows else None,
    }
    (PROCESSED / "cebu_markov_network_diagnostics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
