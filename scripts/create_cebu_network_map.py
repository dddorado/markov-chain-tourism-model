from __future__ import annotations

import csv
import math
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def lonlat_to_tile(lon: float, lat: float, zoom: int) -> tuple[float, float]:
    lat_rad = math.radians(lat)
    n = 2.0**zoom
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.log(math.tan(lat_rad) + 1 / math.cos(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def tile_to_lonlat(x: float, y: float, zoom: int) -> tuple[float, float]:
    n = 2.0**zoom
    lon = x / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * y / n)))
    return lon, math.degrees(lat_rad)


def fetch_tile(x: int, y: int, zoom: int, cache_dir: Path) -> Image.Image:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"{zoom}_{x}_{y}.png"
    if not path.exists():
        url = f"https://tile.openstreetmap.org/{zoom}/{x}/{y}.png"
        response = requests.get(
            url,
            headers={"User-Agent": "Cebu tourism mobility academic visualization"},
            timeout=30,
        )
        response.raise_for_status()
        path.write_bytes(response.content)
        time.sleep(0.2)
    return Image.open(path).convert("RGB")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    nodes = read_csv(PROCESSED / "cebu_nodes.csv")
    edges = read_csv(PROCESSED / "cebu_transition_matrix_long.csv")
    node_by_id = {node["node_id"]: node for node in nodes}

    lats = [float(node["lat"]) for node in nodes]
    lons = [float(node["lon"]) for node in nodes]
    min_lon, max_lon = min(lons) - 0.18, max(lons) + 0.18
    min_lat, max_lat = min(lats) - 0.18, max(lats) + 0.18

    zoom = 9
    min_tx, max_ty = lonlat_to_tile(min_lon, min_lat, zoom)
    max_tx, min_ty = lonlat_to_tile(max_lon, max_lat, zoom)
    x0, x1 = math.floor(min_tx), math.ceil(max_tx)
    y0, y1 = math.floor(min_ty), math.ceil(max_ty)

    tile_size = 256
    width = (x1 - x0 + 1) * tile_size
    height = (y1 - y0 + 1) * tile_size
    canvas = Image.new("RGB", (width, height), "white")
    cache_dir = ROOT / "data" / "raw" / "osm_tiles"

    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            tile = fetch_tile(x, y, zoom, cache_dir)
            canvas.paste(tile, ((x - x0) * tile_size, (y - y0) * tile_size))

    # Crop the stitched tile image tightly to the requested bounding box.
    top_left_x, top_left_y = lonlat_to_tile(min_lon, max_lat, zoom)
    bottom_right_x, bottom_right_y = lonlat_to_tile(max_lon, min_lat, zoom)
    crop_left = int((top_left_x - x0) * tile_size)
    crop_top = int((top_left_y - y0) * tile_size)
    crop_right = int((bottom_right_x - x0) * tile_size)
    crop_bottom = int((bottom_right_y - y0) * tile_size)
    canvas = canvas.crop((crop_left, crop_top, crop_right, crop_bottom)).convert("RGBA")

    draw = ImageDraw.Draw(canvas, "RGBA")
    w, h = canvas.size

    def to_pixel(lon: float, lat: float) -> tuple[float, float]:
        tx, ty = lonlat_to_tile(lon, lat, zoom)
        px = (tx * tile_size - (x0 * tile_size + crop_left))
        py = (ty * tile_size - (y0 * tile_size + crop_top))
        return px, py

    max_weight = max(float(edge["transition_weight"]) for edge in edges)
    for edge in edges:
        origin = node_by_id[edge["origin_node_id"]]
        destination = node_by_id[edge["destination_node_id"]]
        x_start, y_start = to_pixel(float(origin["lon"]), float(origin["lat"]))
        x_end, y_end = to_pixel(float(destination["lon"]), float(destination["lat"]))
        weight = float(edge["transition_weight"])
        line_width = 1 + 5 * (weight / max_weight)
        draw.line((x_start, y_start, x_end, y_end), fill=(26, 88, 107, 120), width=int(round(line_width)))

        # Small arrow head at the destination end.
        angle = math.atan2(y_end - y_start, x_end - x_start)
        arrow_len = 8 + 4 * (weight / max_weight)
        left = angle + math.pi * 0.82
        right = angle - math.pi * 0.82
        arrow = [
            (x_end, y_end),
            (x_end + arrow_len * math.cos(left), y_end + arrow_len * math.sin(left)),
            (x_end + arrow_len * math.cos(right), y_end + arrow_len * math.sin(right)),
        ]
        draw.polygon(arrow, fill=(26, 88, 107, 130))

    zone_colors = {
        "Gateway": (219, 85, 66, 230),
        "Metro Cebu": (88, 107, 149, 230),
        "Mactan": (126, 90, 43, 230),
        "South Cebu": (47, 111, 115, 230),
        "North Cebu": (110, 82, 135, 230),
        "Upland Cebu": (63, 132, 73, 230),
        "East/North Cebu": (153, 112, 45, 230),
    }
    for node in nodes:
        x, y = to_pixel(float(node["lon"]), float(node["lat"]))
        color = zone_colors.get(node["zone"], (40, 40, 40, 230))
        radius = 5 if node["category"] != "transport" else 6
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color, outline=(255, 255, 255, 240), width=2)

    label_nodes = [
        "Mactan-Cebu International Airport",
        "Magellan's Cross",
        "Moalboal Town",
        "Kawasan Falls",
        "Oslob Whale Shark Watching",
        "Bantayan Island / Santa Fe",
        "Malapascua Island",
    ]
    try:
        font = ImageFont.truetype("arial.ttf", 13)
        small_font = ImageFont.truetype("arial.ttf", 11)
    except OSError:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    for name in label_nodes:
        node = next((candidate for candidate in nodes if candidate["attraction"] == name), None)
        if not node:
            continue
        x, y = to_pixel(float(node["lon"]), float(node["lat"]))
        label = name.replace("Mactan-Cebu International Airport", "MCIA").replace("Oslob Whale Shark Watching", "Oslob")
        bbox = draw.textbbox((x + 8, y - 8), label, font=font)
        draw.rectangle((bbox[0] - 3, bbox[1] - 2, bbox[2] + 3, bbox[3] + 2), fill=(255, 255, 255, 205))
        draw.text((x + 8, y - 8), label, fill=(30, 30, 30, 255), font=font)

    legend_x, legend_y = 14, 14
    legend_items = ["Gateway", "Metro Cebu", "South Cebu", "North Cebu", "Mactan", "Upland Cebu", "East/North Cebu"]
    draw.rectangle((legend_x - 8, legend_y - 8, legend_x + 178, legend_y + 20 + 20 * len(legend_items)), fill=(255, 255, 255, 220))
    draw.text((legend_x, legend_y), "Node zone", fill=(20, 20, 20, 255), font=font)
    for idx, zone in enumerate(legend_items):
        y = legend_y + 22 + idx * 20
        draw.ellipse((legend_x, y, legend_x + 10, y + 10), fill=zone_colors[zone], outline=(255, 255, 255, 255))
        draw.text((legend_x + 16, y - 2), zone, fill=(20, 20, 20, 255), font=small_font)

    attribution = "Map tiles (c) OpenStreetMap contributors; network from Cebu pilot dataset"
    bbox = draw.textbbox((0, 0), attribution, font=small_font)
    draw.rectangle((w - bbox[2] - 18, h - bbox[3] - 14, w, h), fill=(255, 255, 255, 210))
    draw.text((w - bbox[2] - 10, h - bbox[3] - 8), attribution, fill=(30, 30, 30, 255), font=small_font)

    output = FIGURES / "cebu_network_map.png"
    canvas.convert("RGB").save(output, quality=95)
    print(output)


if __name__ == "__main__":
    main()
