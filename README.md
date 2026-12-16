# cep-distance-analysis

Geospatial analysis of distances between companies, banks, and Pacifying Police Units (UPPs) in Brazil, using Python and OpenStreetMap road networks.

---

## Overview

This project provides a reproducible geospatial pipeline for estimating distances between geographic entities, supporting:

- **Geographic distance:** straight-line distance between coordinates.
- **Driving distance:** shortest path through the road network.
- **Walking distance:** shortest path through the pedestrian network.
- **Multiple entity types:** companies, banks and UPPs (and potentially other points of interest).
- **Large-scale processing:** batch computation using local graph data.
- **Reproducible routing:** local road-network graphs, without relying on commercial routing APIs.

The project was developed to estimate distances between Brazilian ZIP codes (CEPs) for studying the spatial distribution and accessibility of businesses and institutions, and the source code is organized into modules to separate data preparation, graph operations, distance computation, and supporting utilities.

The current research application focuses on the relationship between companies, banks, and 38 UPPs in Rio de Janeiro, Brazil. 

* Repository structure (folders and main files):

```text
cep-distance-analysis/
│
├── data/
│   ├── city_graphs/
│   ├── raw/
│   └── processed/
│       ├── CEP_ABERTO/
│       ├── distances/
│       ├── distances_invert/
│       └── OSM/
│
├── notebooks/
│   ├── 01_get_from_OSM.ipynb
│   ├── 02_get_from_cep_aberto.ipynb
│   ├── 03_enrich_with_cep_aberto.ipynb
│   ├── 04_get_from_viacep.ipynb
│   ├── 05_sanity_check.ipynb
│   ├── 06_get_graphs.ipynb
│   └── 07_get_dists.ipynb
│
├── src/
│   ├── data/
│   │   ├── extract_ceps_pyosmium.py
│   │   ├── geocoding.py
│   │   └── search_cep_aberto.py
│   │
│   └── distances/
│       ├── geographic.py
│       ├── matrices.py
│       ├── network_nodes.py
│       └── network.py
│
│
├── README.md
├── requirements.txt
└── .gitignore
```

---

## Motivation

Estimating distances between large volumes of geographic points using commercial services such as Google Maps can be:

- 💸 xpensive, due to per-request pricing.
- 🚫 RSubject to rate limits and usage restrictions.
- 🔒 Difficult to reproduce consistently over time.

This project addresses these limitations through open geospatial data and local network analysis.

The main components are:

- **OpenStreetMap (OSM):** open geographic data used to obtain road and pedestrian networks.
- **OSM PBF extracts:** local datasets used to build network graphs.
- **Python geospatial libraries:** data preparation, geocoding, network analysis, and distance computation.

This approach provides greater control over the data, processing pipeline, and routing methodology.

---

## Architecture

The project follows a modular workflow:

```text
Input datasets
      |
      v
Geocoding and coordinate enrichment
      |
      v
Road network extraction (OSM PBF)
      |
      v
Graph construction
  |           |
  v           v
Driving     Walking
  graph      graph
  |           |
  +-----+-----+
        |
        v
Nearest network node assignment
        |
        v
Distance computation
  |          |
  v          v
Geographic  Network
distance    shortest paths
            (Dijkstra)
        |
        v
Distance matrices
        |
        v
Validation and storage
   (Parquet / DTA / DuckDB)
```

### Main processing stages

1. **Data preparation:** cleaning and standardization of input datasets containing CEPs and entity identifiers.
2. **Geocoding:** obtaining geographic coordinates through OpenStreetMap data, CEP Aberto, caching, and complementary procedures.
3. **Network extraction:** extracting driving and walking networks from local OpenStreetMap PBF files.
4. **Graph construction:** building directed network graphs for different transportation modes.
5. **Nearest-node assignment:** associating each geographic point with its nearest node in the corresponding network.
6. **Distance computation:** calculating straight-line distances and shortest paths through the road and pedestrian networks.
7. **Storage and validation:** organizing distance matrices and intermediate datasets in efficient formats for subsequent analysis.

---

## Tech Stack

| Component | Technology |
|---|---|
| Programming language | Python 3 |
| Geospatial data | OpenStreetMap |
| OSM data extraction | PyOsmium / Pyrosm |
| Network analysis | OSMnx / NetworkX |
| Data processing | Pandas / NumPy |
| Geospatial processing | GeoPandas / Shapely |
| Geocoding and caching | CEP Aberto / DuckDB |
| Storage | Parquet / DuckDB |

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/errearanhas/cep-distance-analysis.git
cd cep-distance-analysis
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

```bash
# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Prepare input data

Place the required input datasets and OpenStreetMap PBF extracts in the directories specified by the project configuration.

Large source datasets and generated network graphs may need to be obtained or generated separately and are not necessarily included in the repository.

---

## Team

- [Matheus Moura](https://ebape.fgv.br/en/people/matheus-moura)
- [Renato Aranha](https://errearanhas.github.io/)
- [Lars Norden](https://ebape.fgv.br/en/people/lars-norden)