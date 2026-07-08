# Cebu Tourism Markov Chain Pilot Dataset

This workspace contains a first-pass, reproducible pilot dataset for studying tourist movement between Cebu attractions using open map, public itinerary, and public tourism-source data.

Published outputs:

- Manuscript: https://dddorado.github.io/markov-chain-tourism-model/manuscript.html
- AJ Presentation: https://dddorado.github.io/markov-chain-tourism-model/aj-presentation.html
- Repository: https://github.com/dddorado/markov-chain-tourism-model

## Current Dataset

Generated files are in `data/processed/`:

- `cebu_sources.csv` - source list with URLs, source types, access date, and notes.
- `cebu_nodes.csv` - 41 Cebu attraction/gateway nodes with coordinates, category, municipality, and zone.
- `cebu_itinerary_sequences.csv` - 24 encoded public-itinerary sequences with ordered stops.
- `cebu_transition_edges.csv` - directed origin-destination pairs with counts, source support, distance, and transition weight.
- `cebu_transition_matrix_long.csv` - Markov-ready long table with normalized transition probabilities.
- `cebu_transition_matrix_wide.csv` - wide origin-by-destination transition matrix.
- `cebu_node_roles.csv` - provisional entry, bridge, and terminal-node indicators using in/out degree, weighted flow, betweenness, and PageRank.
- `cebu_zone_transition_weights.csv` - aggregate transition weights between tourism zones.

Raw audit files are in `data/raw/`:

- `source_access_samples.json` - compact access records and text samples from public source pages.
- `overpass_cebu_attractions.json` - raw Overpass API response for Cebu attraction-related tags.

## Method

The pilot uses a layered approach:

1. Build an attraction-node gazetteer for Cebu using manually seeded attractions and open-web/OSM validation.
2. Encode ordered public itinerary sequences from official tourism pages, open travel guides, public itinerary guides, and attraction guides.
3. Convert adjacent itinerary stops into directed transition edges.
4. Weight transitions by frequency and source diversity.
5. Normalize outgoing edge weights to produce a Markov transition probability matrix.
6. Analyze network roles using directed graph measures.

The current data should be treated as a pilot dataset, not a final statistical sample. The next research-grade step is to expand from 24 to at least 50-100 public itineraries and add a formal codebook for inclusion/exclusion rules.

## Rebuild

Run:

```powershell
python scripts\build_cebu_pilot_dataset.py
python scripts\analyze_cebu_network.py
```

## Important Limitation

The dataset does not bulk scrape Google Maps or Tripadvisor reviews. Those platforms are better used later as limited validation/popularity layers through compliant access paths. The current movement backbone comes from public itinerary order and open geospatial data.
