from __future__ import annotations

import csv
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlencode

import requests


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"


SOURCES = [
    {
        "source_id": "CEB_PROV_TOURISM",
        "source_type": "official tourism page",
        "title": "Tourism in Cebu Province",
        "url": "https://www.cebu.gov.ph/tourism-in-cebu-province/",
        "notes": "Used for provincial tourism context and attraction validation.",
    },
    {
        "source_id": "WIKIVOYAGE_CEBU_CITY",
        "source_type": "open travel guide",
        "title": "Cebu City travel guide",
        "url": "https://en.wikivoyage.org/wiki/Cebu_City",
        "notes": "Used for Cebu City heritage and urban attraction validation.",
    },
    {
        "source_id": "GTP_CEBU_GUIDE",
        "source_type": "public travel guide",
        "title": "Ultimate Travel Guide to Cebu Island",
        "url": "https://guidetothephilippines.ph/articles/ultimate-guides/cebu-travel-guide",
        "notes": "Contains a 5-day Cebu sample itinerary with Cebu City, Moalboal, Kawasan, Oslob, and upland stops.",
    },
    {
        "source_id": "GTP_CEBU_BOHOL",
        "source_type": "public travel guide",
        "title": "Ultimate 1-Week Cebu to Bohol Itinerary",
        "url": "https://guidetothephilippines.ph/articles/what-to-experience/cebu-bohol-itinerary",
        "notes": "Used for Cebu-Bohol routing and alternative Cebu day-trip branches.",
    },
    {
        "source_id": "GTP_MOALBOAL",
        "source_type": "public travel guide",
        "title": "Ultimate Travel Guide to Moalboal Town on Cebu Island",
        "url": "https://guidetothephilippines.ph/articles/ultimate-guides/moalboal-cebu-travel-guide",
        "notes": "Contains a 3-day Moalboal sample itinerary.",
    },
    {
        "source_id": "GTP_KAWASAN",
        "source_type": "public attraction guide",
        "title": "Information about Kawasan Falls",
        "url": "https://guidetothephilippines.ph/destinations-and-attractions/kawasan-falls",
        "notes": "Used for Cebu City/Moalboal/Oslob access relationships to Kawasan Falls.",
    },
    {
        "source_id": "DETOURISTA_CEBU_ATTRACTIONS",
        "source_type": "public travel guide",
        "title": "27 Things to do in Cebu + Tourist Spots",
        "url": "https://www.detourista.com/guide/cebu-attractions/",
        "notes": "Used for Cebu attraction inventory and major destination clusters.",
    },
    {
        "source_id": "DETOURISTA_CEBU_ITINERARY",
        "source_type": "public itinerary",
        "title": "Cebu Itinerary + Budget Travel Guide Blog",
        "url": "https://www.detourista.com/guide/cebu/",
        "notes": "Used for Metro Cebu and island-wide trip structure.",
    },
    {
        "source_id": "POOR_TRAVELER_BANTAYAN",
        "source_type": "public itinerary",
        "title": "Bantayan Island on a Budget: Travel Guide & Itinerary",
        "url": "https://www.thepoortraveler.net/2017/09/bantayan-island-cebu-itinerary/",
        "notes": "Used for Cebu City to North Cebu to Bantayan movement sequence.",
    },
    {
        "source_id": "TRAVEL_UP_SOUTH_CEBU",
        "source_type": "public itinerary",
        "title": "Travel Guide: Cebu Road Trip (South)",
        "url": "https://www.traveling-up.com/travel-guide-cebu-road-trip/",
        "notes": "Used for south Cebu road-trip transitions via Dalaguete, Osmena Peak, Badian, Kawasan, and Moalboal.",
    },
    {
        "source_id": "TRAVEL_UP_OSMENA",
        "source_type": "public attraction guide",
        "title": "Hike to Osmena Peak in Cebu",
        "url": "https://www.traveling-up.com/hike-to-osmena-peak-in-cebu/",
        "notes": "Used for Osmena Peak access and nearby south Cebu attraction relationships.",
    },
    {
        "source_id": "TOURISM_CEBU_LGU_PORTALS",
        "source_type": "tourism portal directory",
        "title": "Cebu Tourism Portals - Official LGU Directory",
        "url": "https://www.tourismcebu.com/tourismportals/",
        "notes": "Used as a directory for LGU validation targets.",
    },
]


NODES = [
    ("N001", "Mactan-Cebu International Airport", "Lapu-Lapu City", "Gateway", "transport", 10.3090, 123.9794),
    ("N002", "Cebu Port / Pier Area", "Cebu City", "Gateway", "transport", 10.2927, 123.9061),
    ("N003", "Cebu South Bus Terminal", "Cebu City", "Gateway", "transport", 10.2958, 123.8938),
    ("N004", "Cebu North Bus Terminal", "Mandaue City", "Gateway", "transport", 10.3304, 123.9347),
    ("N005", "Magellan's Cross", "Cebu City", "Metro Cebu", "heritage", 10.2930, 123.9021),
    ("N006", "Basilica Minore del Santo Nino", "Cebu City", "Metro Cebu", "religious/heritage", 10.2943, 123.9020),
    ("N007", "Fort San Pedro", "Cebu City", "Metro Cebu", "heritage", 10.2925, 123.9058),
    ("N008", "Plaza Independencia", "Cebu City", "Metro Cebu", "park/heritage", 10.2922, 123.9052),
    ("N009", "Cebu Heritage Monument", "Cebu City", "Metro Cebu", "heritage", 10.2973, 123.9020),
    ("N010", "Colon Street", "Cebu City", "Metro Cebu", "heritage/urban", 10.2960, 123.8984),
    ("N011", "Carbon Market", "Cebu City", "Metro Cebu", "market/urban", 10.2940, 123.8955),
    ("N012", "Cebu Taoist Temple", "Cebu City", "Metro Cebu", "religious/viewpoint", 10.3328, 123.8888),
    ("N013", "Temple of Leah", "Cebu City", "Upland Cebu", "viewpoint/heritage", 10.3693, 123.8731),
    ("N014", "Tops Lookout", "Cebu City", "Upland Cebu", "viewpoint", 10.3702, 123.8690),
    ("N015", "Sirao Garden", "Cebu City", "Upland Cebu", "garden/viewpoint", 10.4037, 123.8648),
    ("N016", "Lapu-Lapu Shrine / Mactan Shrine", "Lapu-Lapu City", "Mactan", "heritage", 10.3108, 124.0153),
    ("N017", "Mactan Beach Resort Cluster", "Lapu-Lapu City", "Mactan", "beach/resort", 10.2898, 124.0220),
    ("N018", "10,000 Roses Cafe", "Cordova", "Mactan", "coastal attraction", 10.2555, 123.9494),
    ("N019", "Carcar Heritage District", "Carcar City", "South Cebu", "heritage/food", 10.1063, 123.6402),
    ("N020", "Simala Shrine", "Sibonga", "South Cebu", "religious", 10.0718, 123.5944),
    ("N021", "Moalboal Town", "Moalboal", "South Cebu", "town base", 9.9430, 123.3990),
    ("N022", "Panagsama Beach", "Moalboal", "South Cebu", "beach/diving", 9.9481, 123.3671),
    ("N023", "Moalboal Sardine Run", "Moalboal", "South Cebu", "marine activity", 9.9487, 123.3668),
    ("N024", "Pescador Island", "Moalboal", "South Cebu", "marine/island", 9.9207, 123.3449),
    ("N025", "White Beach / Basdaku", "Moalboal", "South Cebu", "beach", 9.9845, 123.3716),
    ("N026", "Badian Canyoneering Area", "Badian", "South Cebu", "adventure", 9.8299, 123.3742),
    ("N027", "Kawasan Falls", "Badian", "South Cebu", "waterfall", 9.8020, 123.3741),
    ("N028", "Alegria Canyoneering / Kanlaob River", "Alegria", "South Cebu", "adventure", 9.7467, 123.3775),
    ("N029", "Osmena Peak", "Dalaguete", "South Cebu", "mountain/viewpoint", 9.8294, 123.4500),
    ("N030", "Dalaguete Junction / Town", "Dalaguete", "South Cebu", "town base", 9.7612, 123.5349),
    ("N031", "Oslob Whale Shark Watching", "Oslob", "South Cebu", "marine activity", 9.4633, 123.3794),
    ("N032", "Tumalog Falls", "Oslob", "South Cebu", "waterfall", 9.4844, 123.3905),
    ("N033", "Sumilon Island", "Oslob", "South Cebu", "island/beach", 9.4324, 123.3869),
    ("N034", "Boljoon Church", "Boljoon", "South Cebu", "religious/heritage", 9.6280, 123.4785),
    ("N035", "Hagnaya Port", "San Remigio", "North Cebu", "transport", 11.0923, 123.9438),
    ("N036", "Bantayan Island / Santa Fe", "Santa Fe", "North Cebu", "island/beach", 11.1543, 123.8050),
    ("N037", "Kota Beach", "Santa Fe", "North Cebu", "beach", 11.1531, 123.8027),
    ("N038", "Ogtong Cave", "Santa Fe", "North Cebu", "cave/resort", 11.1694, 123.7837),
    ("N039", "Maya Port", "Daanbantayan", "North Cebu", "transport", 11.2754, 124.0559),
    ("N040", "Malapascua Island", "Daanbantayan", "North Cebu", "island/diving", 11.3304, 124.1142),
    ("N041", "Camotes Islands", "Camotes", "East/North Cebu", "island/beach", 10.6510, 124.3430),
]


ITINERARIES = [
    ("IT001", "GTP_CEBU_GUIDE", "Day 1 Cebu City exploration", ["Mactan-Cebu International Airport", "Magellan's Cross", "Basilica Minore del Santo Nino", "Fort San Pedro", "Plaza Independencia", "Cebu Heritage Monument", "Temple of Leah", "Cebu Taoist Temple", "Tops Lookout"]),
    ("IT002", "GTP_CEBU_GUIDE", "Moalboal and island adventure branch", ["Cebu South Bus Terminal", "Moalboal Town", "Panagsama Beach", "Moalboal Sardine Run", "Pescador Island", "White Beach / Basdaku"]),
    ("IT003", "GTP_CEBU_GUIDE", "Kawasan and canyoneering branch", ["Moalboal Town", "Badian Canyoneering Area", "Kawasan Falls", "Moalboal Town"]),
    ("IT004", "GTP_CEBU_GUIDE", "Oslob branch", ["Cebu South Bus Terminal", "Oslob Whale Shark Watching", "Sumilon Island", "Tumalog Falls"]),
    ("IT005", "GTP_MOALBOAL", "Moalboal 3-day sample day 1", ["Cebu South Bus Terminal", "Moalboal Town", "Panagsama Beach", "Moalboal Sardine Run", "Panagsama Beach"]),
    ("IT006", "GTP_MOALBOAL", "Moalboal 3-day sample day 2", ["Moalboal Town", "Badian Canyoneering Area", "Kawasan Falls", "Moalboal Town"]),
    ("IT007", "GTP_MOALBOAL", "Moalboal 3-day sample day 3", ["Moalboal Town", "Pescador Island", "Moalboal Town", "Cebu South Bus Terminal"]),
    ("IT008", "GTP_KAWASAN", "Kawasan from Cebu City via Barili", ["Cebu South Bus Terminal", "Moalboal Town", "Kawasan Falls"]),
    ("IT009", "GTP_KAWASAN", "Kawasan from Oslob access", ["Oslob Whale Shark Watching", "Tumalog Falls", "Kawasan Falls"]),
    ("IT010", "GTP_CEBU_BOHOL", "Cebu-Bohol Cebu day branch option Oslob", ["Mactan-Cebu International Airport", "Oslob Whale Shark Watching", "Sumilon Island", "Tumalog Falls", "Cebu Port / Pier Area"]),
    ("IT011", "GTP_CEBU_BOHOL", "Cebu-Bohol Cebu day branch option Moalboal", ["Mactan-Cebu International Airport", "Moalboal Town", "Panagsama Beach", "Moalboal Sardine Run", "Kawasan Falls", "Cebu Port / Pier Area"]),
    ("IT012", "DETOURISTA_CEBU_ATTRACTIONS", "Cebu city heritage cluster", ["Magellan's Cross", "Basilica Minore del Santo Nino", "Fort San Pedro", "Cebu Heritage Monument", "Colon Street", "Carbon Market"]),
    ("IT013", "DETOURISTA_CEBU_ATTRACTIONS", "Mactan heritage and resort cluster", ["Mactan-Cebu International Airport", "Lapu-Lapu Shrine / Mactan Shrine", "Mactan Beach Resort Cluster", "10,000 Roses Cafe"]),
    ("IT014", "DETOURISTA_CEBU_ATTRACTIONS", "South Cebu highlights", ["Carcar Heritage District", "Moalboal Town", "Panagsama Beach", "Pescador Island", "Kawasan Falls", "Oslob Whale Shark Watching", "Tumalog Falls", "Sumilon Island"]),
    ("IT015", "DETOURISTA_CEBU_ITINERARY", "Metro Cebu short itinerary", ["Mactan-Cebu International Airport", "Magellan's Cross", "Basilica Minore del Santo Nino", "Fort San Pedro", "Cebu Taoist Temple", "Tops Lookout"]),
    ("IT016", "POOR_TRAVELER_BANTAYAN", "Bantayan access route", ["Mactan-Cebu International Airport", "Cebu North Bus Terminal", "Hagnaya Port", "Bantayan Island / Santa Fe"]),
    ("IT017", "POOR_TRAVELER_BANTAYAN", "Bantayan island sample movement", ["Bantayan Island / Santa Fe", "Kota Beach", "Ogtong Cave", "Bantayan Island / Santa Fe"]),
    ("IT018", "TRAVEL_UP_SOUTH_CEBU", "South Cebu road trip loop", ["Cebu South Bus Terminal", "Carcar Heritage District", "Simala Shrine", "Dalaguete Junction / Town", "Osmena Peak", "Badian Canyoneering Area", "Kawasan Falls", "Moalboal Town", "Cebu South Bus Terminal"]),
    ("IT019", "TRAVEL_UP_SOUTH_CEBU", "Dalaguete to Badian crossing", ["Dalaguete Junction / Town", "Osmena Peak", "Badian Canyoneering Area", "Kawasan Falls", "Moalboal Town"]),
    ("IT020", "TRAVEL_UP_OSMENA", "Osmena Peak nearby south Cebu", ["Cebu South Bus Terminal", "Dalaguete Junction / Town", "Osmena Peak", "Kawasan Falls", "Moalboal Town"]),
    ("IT021", "WIKIVOYAGE_CEBU_CITY", "Cebu City core walk", ["Colon Street", "Carbon Market", "Magellan's Cross", "Basilica Minore del Santo Nino", "Fort San Pedro", "Plaza Independencia"]),
    ("IT022", "CEB_PROV_TOURISM", "Province-wide major destination chain for validation", ["Mactan-Cebu International Airport", "Cebu Port / Pier Area", "Magellan's Cross", "Moalboal Town", "Kawasan Falls", "Oslob Whale Shark Watching", "Bantayan Island / Santa Fe", "Malapascua Island"]),
    ("IT023", "TOURISM_CEBU_LGU_PORTALS", "North Cebu island access chain", ["Cebu North Bus Terminal", "Maya Port", "Malapascua Island"]),
    ("IT024", "TOURISM_CEBU_LGU_PORTALS", "Camotes access placeholder route", ["Cebu Port / Pier Area", "Camotes Islands"]),
]


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(h))


def fetch_url(url: str) -> dict:
    try:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "Academic Cebu tourism Markov pilot dataset; contact: local research use"},
        )
        return {
            "url": url,
            "status_code": response.status_code,
            "content_type": response.headers.get("content-type", ""),
            "text_sample": response.text[:5000],
        }
    except Exception as exc:
        return {"url": url, "status_code": None, "content_type": "", "error": str(exc)}


def fetch_overpass() -> dict:
    query = r"""
    [out:json][timeout:60];
    area["ISO3166-2"="PH-CEB"]->.searchArea;
    (
      nwr["tourism"~"^(attraction|museum|viewpoint|theme_park|zoo)$"](area.searchArea);
      nwr["historic"~"^(monument|church|ruins|fort|memorial|heritage)$"](area.searchArea);
      nwr["natural"~"^(beach|peak|cave_entrance)$"](area.searchArea);
      nwr["waterway"="waterfall"](area.searchArea);
      nwr["leisure"~"^(park|garden|nature_reserve)$"](area.searchArea);
      nwr["amenity"="place_of_worship"](area.searchArea);
    );
    out center tags;
    """
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            timeout=90,
            headers={"User-Agent": "Academic Cebu tourism Markov pilot dataset"},
        )
        return {"status_code": response.status_code, "json": response.json()}
    except Exception as exc:
        return {"status_code": None, "error": str(exc)}


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    # Keep raw source snapshots small: enough to document access and basic availability.
    source_access = []
    for source in SOURCES:
        record = fetch_url(source["url"])
        record.update({"source_id": source["source_id"], "access_date": "2026-05-17"})
        source_access.append(record)
        time.sleep(0.5)
    (RAW / "source_access_samples.json").write_text(json.dumps(source_access, indent=2), encoding="utf-8")

    overpass = fetch_overpass()
    (RAW / "overpass_cebu_attractions.json").write_text(json.dumps(overpass, indent=2), encoding="utf-8")

    source_rows = [{**source, "access_date": "2026-05-17"} for source in SOURCES]
    write_csv(PROCESSED / "cebu_sources.csv", source_rows, ["source_id", "source_type", "title", "url", "access_date", "notes"])

    node_rows = []
    for node_id, name, municipality, zone, category, lat, lon in NODES:
        node_rows.append(
            {
                "node_id": node_id,
                "attraction": name,
                "municipality": municipality,
                "zone": zone,
                "category": category,
                "lat": lat,
                "lon": lon,
                "coordinate_source": "manual_seed_cross_checked_with_open_web_osm_where_available",
            }
        )
    write_csv(PROCESSED / "cebu_nodes.csv", node_rows, ["node_id", "attraction", "municipality", "zone", "category", "lat", "lon", "coordinate_source"])

    node_by_name = {row["attraction"]: row for row in node_rows}
    seq_rows = []
    edge_counter: Counter[tuple[str, str]] = Counter()
    edge_sources: defaultdict[tuple[str, str], set[str]] = defaultdict(set)
    edge_itineraries: defaultdict[tuple[str, str], set[str]] = defaultdict(set)

    for itinerary_id, source_id, title, sequence in ITINERARIES:
        for order, attraction in enumerate(sequence, start=1):
            node = node_by_name[attraction]
            seq_rows.append(
                {
                    "itinerary_id": itinerary_id,
                    "source_id": source_id,
                    "itinerary_title": title,
                    "sequence_order": order,
                    "node_id": node["node_id"],
                    "attraction": attraction,
                }
            )
        for origin, destination in zip(sequence, sequence[1:]):
            key = (origin, destination)
            edge_counter[key] += 1
            edge_sources[key].add(source_id)
            edge_itineraries[key].add(itinerary_id)

    write_csv(PROCESSED / "cebu_itinerary_sequences.csv", seq_rows, ["itinerary_id", "source_id", "itinerary_title", "sequence_order", "node_id", "attraction"])

    edge_rows = []
    for (origin, destination), count in edge_counter.most_common():
        o_node = node_by_name[origin]
        d_node = node_by_name[destination]
        distance = haversine_km((float(o_node["lat"]), float(o_node["lon"])), (float(d_node["lat"]), float(d_node["lon"])))
        source_diversity = len(edge_sources[(origin, destination)])
        weight = count * (1 + 0.15 * (source_diversity - 1))
        edge_rows.append(
            {
                "origin_node_id": o_node["node_id"],
                "origin": origin,
                "destination_node_id": d_node["node_id"],
                "destination": destination,
                "transition_count": count,
                "source_diversity": source_diversity,
                "itinerary_ids": ";".join(sorted(edge_itineraries[(origin, destination)])),
                "source_ids": ";".join(sorted(edge_sources[(origin, destination)])),
                "great_circle_km": round(distance, 2),
                "transition_weight": round(weight, 4),
            }
        )
    write_csv(
        PROCESSED / "cebu_transition_edges.csv",
        edge_rows,
        ["origin_node_id", "origin", "destination_node_id", "destination", "transition_count", "source_diversity", "itinerary_ids", "source_ids", "great_circle_km", "transition_weight"],
    )

    outgoing_weight = defaultdict(float)
    for row in edge_rows:
        outgoing_weight[row["origin_node_id"]] += float(row["transition_weight"])

    matrix_rows = []
    for row in edge_rows:
        probability = float(row["transition_weight"]) / outgoing_weight[row["origin_node_id"]]
        matrix_rows.append({**row, "transition_probability": round(probability, 6)})
    write_csv(
        PROCESSED / "cebu_transition_matrix_long.csv",
        matrix_rows,
        ["origin_node_id", "origin", "destination_node_id", "destination", "transition_count", "source_diversity", "itinerary_ids", "source_ids", "great_circle_km", "transition_weight", "transition_probability"],
    )

    attractions = [row["attraction"] for row in node_rows]
    prob_lookup = {(row["origin"], row["destination"]): row["transition_probability"] for row in matrix_rows}
    wide_rows = []
    for origin in attractions:
        row = {"origin": origin}
        for destination in attractions:
            row[destination] = 0 if origin == destination else prob_lookup.get((origin, destination), 0)
        wide_rows.append(row)
    write_csv(PROCESSED / "cebu_transition_matrix_wide.csv", wide_rows, ["origin", *attractions])

    summary = {
        "nodes": len(node_rows),
        "sources": len(source_rows),
        "itineraries": len(ITINERARIES),
        "sequence_records": len(seq_rows),
        "unique_directed_edges": len(edge_rows),
        "overpass_status_code": overpass.get("status_code"),
        "overpass_element_count": len(overpass.get("json", {}).get("elements", [])) if "json" in overpass else 0,
    }
    (PROCESSED / "cebu_dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
