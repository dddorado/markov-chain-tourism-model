from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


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


def invert_matrix(matrix: list[list[float]]) -> list[list[float]] | None:
    n = len(matrix)
    aug = [[*matrix[i], *[1.0 if i == j else 0.0 for j in range(n)]] for i in range(n)]
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(aug[r][i]))
        aug[i], aug[pivot] = aug[pivot], aug[i]
        if abs(aug[i][i]) < 1e-12:
            return None
        divisor = aug[i][i]
        aug[i] = [value / divisor for value in aug[i]]
        for r in range(n):
            if r == i:
                continue
            factor = aug[r][i]
            aug[r] = [aug[r][c] - factor * aug[i][c] for c in range(2 * n)]
    return [row[n:] for row in aug]


def ols(y: list[float], columns: list[list[float]], names: list[str]) -> list[dict]:
    x = [[1.0, *row] for row in zip(*columns)]
    names = ["intercept", *names]
    xtx = [[sum(row[i] * row[j] for row in x) for j in range(len(names))] for i in range(len(names))]
    xty = [sum(row[i] * yy for row, yy in zip(x, y)) for i in range(len(names))]

    matrix = [xtx[i] + [xty[i]] for i in range(len(names))]
    n = len(names)
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(matrix[r][i]))
        matrix[i], matrix[pivot] = matrix[pivot], matrix[i]
        if abs(matrix[i][i]) < 1e-12:
            continue
        divisor = matrix[i][i]
        matrix[i] = [value / divisor for value in matrix[i]]
        for r in range(n):
            if r == i:
                continue
            factor = matrix[r][i]
            matrix[r] = [matrix[r][c] - factor * matrix[i][c] for c in range(n + 1)]

    betas = [matrix[i][-1] for i in range(n)]
    fitted = [sum(beta * value for beta, value in zip(betas, row)) for row in x]
    residuals = [yy - fit for yy, fit in zip(y, fitted)]
    dof = max(len(y) - n, 1)
    sigma2 = sum(resid**2 for resid in residuals) / dof
    inv_xtx = invert_matrix(xtx)

    rows = []
    for idx, name in enumerate(names):
        se = math.sqrt(max(sigma2 * inv_xtx[idx][idx], 0)) if inv_xtx else float("nan")
        rows.append(
            {
                "term": name,
                "estimate": round(betas[idx], 6),
                "std_error": round(se, 6) if not math.isnan(se) else "",
                "t_value": round(betas[idx] / se, 6) if se and not math.isnan(se) else "",
            }
        )

    ss_total = sum((yy - sum(y) / len(y)) ** 2 for yy in y)
    ss_resid = sum(resid**2 for resid in residuals)
    r2 = 1 - ss_resid / ss_total if ss_total else 0.0
    rows.append({"term": "model_r_squared", "estimate": round(r2, 6), "std_error": "", "t_value": ""})
    return rows


def gini(values: list[float]) -> float:
    values = sorted(value for value in values if value >= 0)
    total = sum(values)
    if not values or total == 0:
        return 0.0
    n = len(values)
    return (2 * sum((idx + 1) * value for idx, value in enumerate(values))) / (n * total) - (n + 1) / n


def main() -> None:
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")
    sequences = read_csv(PROCESSED / "cebu_itinerary_sequences.csv")
    municipality_concentration = read_csv(PROCESSED / "cebu_municipality_concentration.csv")

    node_by_id = {row["node_id"]: row for row in nodes}
    stop_counts = Counter(row["node_id"] for row in sequences)
    source_sets: defaultdict[str, set[str]] = defaultdict(set)
    for row in sequences:
        source_sets[row["node_id"]].add(row["source_id"])

    y_transition = [math.log1p(float(edge["transition_count"])) for edge in edges]
    y_visibility = [math.log1p(float(edge["source_diversity"])) for edge in edges]
    log_distance = []
    same_zone = []
    gateway_origin = []
    same_category = []
    heritage_endpoint = []
    endpoint_stop_visibility = []
    destination_gateway = []

    for edge in edges:
        origin = node_by_id[edge["origin_node_id"]]
        destination = node_by_id[edge["destination_node_id"]]
        origin_category = origin["category"].split("/")[0]
        destination_category = destination["category"].split("/")[0]
        origin_stops = stop_counts[edge["origin_node_id"]]
        destination_stops = stop_counts[edge["destination_node_id"]]

        log_distance.append(math.log1p(float(edge["great_circle_km"])))
        same_zone.append(1.0 if origin["zone"] == destination["zone"] else 0.0)
        gateway_origin.append(1.0 if origin["zone"] == "Gateway" or origin["category"] == "transport" else 0.0)
        destination_gateway.append(1.0 if destination["zone"] == "Gateway" or destination["category"] == "transport" else 0.0)
        same_category.append(1.0 if origin_category == destination_category else 0.0)
        heritage_endpoint.append(1.0 if "heritage" in origin["category"] or "heritage" in destination["category"] else 0.0)
        endpoint_stop_visibility.append(math.log1p(origin_stops + destination_stops))

    structural_rows = ols(
        y_transition,
        [log_distance, same_zone, gateway_origin, same_category],
        ["log1p_distance_km", "same_zone", "gateway_origin", "same_category"],
    )
    write_csv(PROCESSED / "cebu_structural_mobility_model.csv", structural_rows, ["term", "estimate", "std_error", "t_value"])

    visibility_rows = ols(
        y_visibility,
        [log_distance, same_zone, gateway_origin, destination_gateway, same_category, heritage_endpoint, endpoint_stop_visibility],
        [
            "log1p_distance_km",
            "same_zone",
            "gateway_origin",
            "destination_gateway",
            "same_category",
            "heritage_endpoint",
            "endpoint_stop_visibility",
        ],
    )
    write_csv(PROCESSED / "cebu_visibility_mediation_model.csv", visibility_rows, ["term", "estimate", "std_error", "t_value"])

    municipality_activity = {
        row["municipality"]: float(row["total_activity_weight"]) for row in municipality_concentration
    }
    node_municipalities = sorted({row["municipality"] for row in nodes})
    total_activity = sum(municipality_activity.values())
    justice_rows = []
    for municipality in node_municipalities:
        node_count = sum(1 for row in nodes if row["municipality"] == municipality)
        activity = municipality_activity.get(municipality, 0.0)
        visibility_ratio = activity / total_activity if total_activity else 0.0
        justice_rows.append(
            {
                "municipality": municipality,
                "node_count": node_count,
                "transition_activity_weight": round(activity, 6),
                "municipality_visibility_ratio": round(visibility_ratio, 6),
                "omitted_from_transition_network": 1 if activity == 0 else 0,
            }
        )

    justice_rows.sort(key=lambda row: row["municipality_visibility_ratio"], reverse=True)
    write_csv(
        PROCESSED / "cebu_municipality_visibility_justice.csv",
        justice_rows,
        [
            "municipality",
            "node_count",
            "transition_activity_weight",
            "municipality_visibility_ratio",
            "omitted_from_transition_network",
        ],
    )

    ratios = [float(row["municipality_visibility_ratio"]) for row in justice_rows]
    sorted_ratios = sorted(ratios)
    bottom_half_share = sum(sorted_ratios[: max(len(sorted_ratios) // 2, 1)])
    omitted_count = sum(int(row["omitted_from_transition_network"]) for row in justice_rows)
    summary = {
        "structural_model_r_squared": next(float(row["estimate"]) for row in structural_rows if row["term"] == "model_r_squared"),
        "visibility_model_r_squared": next(float(row["estimate"]) for row in visibility_rows if row["term"] == "model_r_squared"),
        "municipality_visibility_gini": round(gini(ratios), 6),
        "municipality_omission_rate": round(omitted_count / len(justice_rows), 6),
        "bottom_half_visibility_share": round(bottom_half_share, 6),
        "municipality_count": len(justice_rows),
    }
    (PROCESSED / "cebu_final_revision_diagnostics_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
