from __future__ import annotations

import csv
import json
import math
import random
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


def pearson(x: list[float], y: list[float]) -> float:
    if len(x) < 2:
        return 0.0
    x_mean = sum(x) / len(x)
    y_mean = sum(y) / len(y)
    num = sum((a - x_mean) * (b - y_mean) for a, b in zip(x, y))
    den_x = math.sqrt(sum((a - x_mean) ** 2 for a in x))
    den_y = math.sqrt(sum((b - y_mean) ** 2 for b in y))
    return num / (den_x * den_y) if den_x and den_y else 0.0


def ols(y: list[float], columns: list[list[float]], names: list[str]) -> list[dict]:
    # Small dependency-free normal equation solver with Gaussian elimination.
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


def entropy(probabilities: list[float]) -> float:
    return -sum(p * math.log(p) for p in probabilities if p > 0)


def transition_counter_from_itineraries(itineraries: list[list[str]]) -> Counter[tuple[str, str]]:
    counter: Counter[tuple[str, str]] = Counter()
    for sequence in itineraries:
        counter.update(zip(sequence, sequence[1:]))
    return counter


def normalize(counter: Counter[tuple[str, str]]) -> dict[tuple[str, str], float]:
    outgoing: defaultdict[str, int] = defaultdict(int)
    for (origin, _destination), count in counter.items():
        outgoing[origin] += count
    return {edge: count / outgoing[edge[0]] for edge, count in counter.items() if outgoing[edge[0]]}


def main() -> None:
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    sources = read_csv(PROCESSED / "cebu_sources.csv")
    sequences = read_csv(PROCESSED / "cebu_itinerary_sequences.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")

    source_type = {row["source_id"]: row["source_type"] for row in sources}
    node_by_id = {row["node_id"]: row for row in nodes}
    node_by_name = {row["attraction"]: row for row in nodes}

    grouped: defaultdict[str, list[dict]] = defaultdict(list)
    for row in sequences:
        grouped[row["itinerary_id"]].append(row)
    itineraries = []
    itinerary_sources = {}
    for itinerary_id, rows in grouped.items():
        ordered = sorted(rows, key=lambda row: int(row["sequence_order"]))
        itineraries.append([row["attraction"] for row in ordered])
        itinerary_sources[itinerary_id] = ordered[0]["source_id"]

    source_counts = Counter(itinerary_sources.values())
    source_type_counts = Counter(source_type.get(source_id, "unknown") for source_id in itinerary_sources.values())
    source_rows = []
    for source_id, count in sorted(source_counts.items(), key=lambda item: item[1], reverse=True):
        source_rows.append(
            {
                "source_id": source_id,
                "source_type": source_type.get(source_id, "unknown"),
                "itinerary_count": count,
                "share": round(count / len(itineraries), 6),
            }
        )
    write_csv(PROCESSED / "cebu_source_composition.csv", source_rows, ["source_id", "source_type", "itinerary_count", "share"])

    source_type_rows = [
        {"source_type": source_type_name, "itinerary_count": count, "share": round(count / len(itineraries), 6)}
        for source_type_name, count in sorted(source_type_counts.items(), key=lambda item: item[1], reverse=True)
    ]
    write_csv(PROCESSED / "cebu_source_type_composition.csv", source_type_rows, ["source_type", "itinerary_count", "share"])

    length_rows = []
    for itinerary_id, rows in grouped.items():
        ordered = sorted(rows, key=lambda row: int(row["sequence_order"]))
        length_rows.append(
            {
                "itinerary_id": itinerary_id,
                "source_id": ordered[0]["source_id"],
                "source_type": source_type.get(ordered[0]["source_id"], "unknown"),
                "stop_count": len(ordered),
                "transition_count": max(len(ordered) - 1, 0),
            }
        )
    write_csv(PROCESSED / "cebu_itinerary_length_distribution.csv", length_rows, ["itinerary_id", "source_id", "source_type", "stop_count", "transition_count"])

    # Edge-level explanatory diagnostics.
    y = [math.log1p(float(edge["transition_count"])) for edge in edges]
    log_distance = [math.log1p(float(edge["great_circle_km"])) for edge in edges]
    same_zone = []
    gateway_origin = []
    source_diversity = []
    same_category = []
    for edge in edges:
        origin = node_by_id[edge["origin_node_id"]]
        destination = node_by_id[edge["destination_node_id"]]
        same_zone.append(1.0 if origin["zone"] == destination["zone"] else 0.0)
        gateway_origin.append(1.0 if origin["zone"] == "Gateway" or origin["category"] == "transport" else 0.0)
        source_diversity.append(float(edge["source_diversity"]))
        same_category.append(1.0 if origin["category"].split("/")[0] == destination["category"].split("/")[0] else 0.0)
    ols_rows = ols(y, [log_distance, same_zone, gateway_origin, source_diversity, same_category], ["log1p_distance_km", "same_zone", "gateway_origin", "source_diversity", "same_category"])
    write_csv(PROCESSED / "cebu_transition_driver_ols.csv", ols_rows, ["term", "estimate", "std_error", "t_value"])

    driver_summary = {
        "pearson_log_count_log_distance": round(pearson(y, log_distance), 6),
        "pearson_log_count_source_diversity": round(pearson(y, source_diversity), 6),
        "mean_transition_count_same_zone": round(sum(float(edge["transition_count"]) for edge, same in zip(edges, same_zone) if same) / max(sum(same_zone), 1), 6),
        "mean_transition_count_cross_zone": round(sum(float(edge["transition_count"]) for edge, same in zip(edges, same_zone) if not same) / max(len(same_zone) - sum(same_zone), 1), 6),
    }
    (PROCESSED / "cebu_transition_driver_summary.json").write_text(json.dumps(driver_summary, indent=2), encoding="utf-8")

    # Bootstrap stability of top observed transitions.
    observed_counter = transition_counter_from_itineraries(itineraries)
    observed_prob = normalize(observed_counter)
    top_edges = [edge for edge, _count in observed_counter.most_common(15)]
    rng = random.Random(20260517)
    bootstrap_records = {edge: [] for edge in top_edges}
    for _ in range(500):
        sample = [rng.choice(itineraries) for _ in itineraries]
        sample_prob = normalize(transition_counter_from_itineraries(sample))
        for edge in top_edges:
            bootstrap_records[edge].append(sample_prob.get(edge, 0.0))
    bootstrap_rows = []
    for edge, values in bootstrap_records.items():
        sorted_values = sorted(values)
        bootstrap_rows.append(
            {
                "origin": edge[0],
                "destination": edge[1],
                "observed_probability": round(observed_prob.get(edge, 0.0), 6),
                "bootstrap_mean": round(sum(values) / len(values), 6),
                "bootstrap_p05": round(sorted_values[int(0.05 * (len(sorted_values) - 1))], 6),
                "bootstrap_p95": round(sorted_values[int(0.95 * (len(sorted_values) - 1))], 6),
                "nonzero_share": round(sum(1 for value in values if value > 0) / len(values), 6),
            }
        )
    write_csv(PROCESSED / "cebu_bootstrap_transition_stability.csv", bootstrap_rows, ["origin", "destination", "observed_probability", "bootstrap_mean", "bootstrap_p05", "bootstrap_p95", "nonzero_share"])

    # Leave-one-source-out sensitivity.
    loo_rows = []
    for source_id in sorted(set(itinerary_sources.values())):
        subset = []
        for itinerary_id, rows in grouped.items():
            if itinerary_sources[itinerary_id] == source_id:
                continue
            ordered = sorted(rows, key=lambda row: int(row["sequence_order"]))
            subset.append([row["attraction"] for row in ordered])
        probs = normalize(transition_counter_from_itineraries(subset))
        observed_vector = []
        subset_vector = []
        for edge in top_edges:
            observed_vector.append(observed_prob.get(edge, 0.0))
            subset_vector.append(probs.get(edge, 0.0))
        loo_rows.append(
            {
                "excluded_source_id": source_id,
                "excluded_source_type": source_type.get(source_id, "unknown"),
                "remaining_itineraries": len(subset),
                "top_edge_probability_correlation": round(pearson(observed_vector, subset_vector), 6),
                "mean_absolute_probability_change": round(sum(abs(a - b) for a, b in zip(observed_vector, subset_vector)) / len(top_edges), 6),
            }
        )
    write_csv(PROCESSED / "cebu_leave_one_source_out.csv", loo_rows, ["excluded_source_id", "excluded_source_type", "remaining_itineraries", "top_edge_probability_correlation", "mean_absolute_probability_change"])

    # First- vs second-order predictive log likelihood with add-one smoothing.
    all_nodes = sorted(node_by_name)
    state_count = len(all_nodes)
    first_counts: defaultdict[str, Counter[str]] = defaultdict(Counter)
    second_counts: defaultdict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    test_events = []
    for sequence in itineraries:
        for a, b in zip(sequence, sequence[1:]):
            first_counts[a][b] += 1
        for a, b, c in zip(sequence, sequence[1:], sequence[2:]):
            second_counts[(a, b)][c] += 1
            test_events.append((a, b, c))

    first_ll = 0.0
    second_ll = 0.0
    for a, b, c in test_events:
        first_total = sum(first_counts[b].values())
        first_ll += math.log((first_counts[b][c] + 1) / (first_total + state_count))
        second_total = sum(second_counts[(a, b)].values())
        second_ll += math.log((second_counts[(a, b)][c] + 1) / (second_total + state_count))
    model_rows = [
        {
            "model": "first_order",
            "evaluated_events": len(test_events),
            "log_likelihood": round(first_ll, 6),
            "mean_log_likelihood": round(first_ll / len(test_events), 6) if test_events else "",
            "perplexity": round(math.exp(-first_ll / len(test_events)), 6) if test_events else "",
        },
        {
            "model": "second_order",
            "evaluated_events": len(test_events),
            "log_likelihood": round(second_ll, 6),
            "mean_log_likelihood": round(second_ll / len(test_events), 6) if test_events else "",
            "perplexity": round(math.exp(-second_ll / len(test_events)), 6) if test_events else "",
        },
    ]
    write_csv(PROCESSED / "cebu_markov_order_comparison.csv", model_rows, ["model", "evaluated_events", "log_likelihood", "mean_log_likelihood", "perplexity"])

    summary = {
        "itinerary_count": len(itineraries),
        "mean_stops_per_itinerary": round(sum(row["stop_count"] for row in [{"stop_count": int(r["stop_count"])} for r in length_rows]) / len(length_rows), 4),
        "source_count": len(source_counts),
        "source_type_count": len(source_type_counts),
        "driver_summary": driver_summary,
        "bootstrap_iterations": 500,
        "second_order_events": len(test_events),
    }
    (PROCESSED / "cebu_inferential_diagnostics_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
