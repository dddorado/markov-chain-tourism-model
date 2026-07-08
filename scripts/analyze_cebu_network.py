from __future__ import annotations

import csv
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


def main() -> None:
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")
    node_by_id = {row["node_id"]: row for row in nodes}

    graph = nx.DiGraph()
    for node in nodes:
        graph.add_node(node["node_id"], **node)
    for edge in edges:
        graph.add_edge(
            edge["origin_node_id"],
            edge["destination_node_id"],
            probability=float(edge["transition_probability"]),
            weight=float(edge["transition_weight"]),
            count=int(edge["transition_count"]),
        )

    in_weight = defaultdict(float)
    out_weight = defaultdict(float)
    for edge in edges:
        in_weight[edge["destination_node_id"]] += float(edge["transition_weight"])
        out_weight[edge["origin_node_id"]] += float(edge["transition_weight"])

    betweenness = nx.betweenness_centrality(graph, weight=None, normalized=True)
    pagerank = nx.pagerank(graph, weight="probability") if graph.number_of_edges() else {}

    rows = []
    for node_id, node in node_by_id.items():
        indeg = graph.in_degree(node_id)
        outdeg = graph.out_degree(node_id)
        weighted_in = in_weight[node_id]
        weighted_out = out_weight[node_id]
        if outdeg == 0 and indeg > 0:
            role = "terminal"
        elif weighted_in == 0 and weighted_out > 0:
            role = "entry/source"
        elif betweenness.get(node_id, 0) >= 0.025:
            role = "bridge"
        elif weighted_in > weighted_out * 1.5:
            role = "sink/terminal-leaning"
        elif weighted_out > weighted_in * 1.5:
            role = "source/redistributor"
        else:
            role = "intermediate"

        rows.append(
            {
                "node_id": node_id,
                "attraction": node["attraction"],
                "municipality": node["municipality"],
                "zone": node["zone"],
                "category": node["category"],
                "in_degree": indeg,
                "out_degree": outdeg,
                "weighted_in": round(weighted_in, 4),
                "weighted_out": round(weighted_out, 4),
                "betweenness": round(betweenness.get(node_id, 0), 6),
                "pagerank": round(pagerank.get(node_id, 0), 6),
                "provisional_role": role,
            }
        )

    rows.sort(key=lambda row: (float(row["betweenness"]), float(row["pagerank"])), reverse=True)
    write_csv(
        PROCESSED / "cebu_node_roles.csv",
        rows,
        ["node_id", "attraction", "municipality", "zone", "category", "in_degree", "out_degree", "weighted_in", "weighted_out", "betweenness", "pagerank", "provisional_role"],
    )

    zone_weights = defaultdict(float)
    for edge in edges:
        origin_zone = node_by_id[edge["origin_node_id"]]["zone"]
        destination_zone = node_by_id[edge["destination_node_id"]]["zone"]
        zone_weights[(origin_zone, destination_zone)] += float(edge["transition_weight"])

    zone_rows = [
        {"origin_zone": origin, "destination_zone": destination, "transition_weight": round(weight, 4)}
        for (origin, destination), weight in sorted(zone_weights.items(), key=lambda item: item[1], reverse=True)
    ]
    write_csv(PROCESSED / "cebu_zone_transition_weights.csv", zone_rows, ["origin_zone", "destination_zone", "transition_weight"])

    print(f"Wrote {len(rows)} node-role rows and {len(zone_rows)} zone-transition rows.")


if __name__ == "__main__":
    main()
