# cep-distance-analysis

Large-scale distance estimation between Brazilian ZIP codes (CEPs) using Python, OpenStreetMap, and OSRM.

---

##  Overview

This project provides a reproducible pipeline to compute distances between pairs of Brazilian ZIP codes (CEPs), supporting:

- 🚗 Driving distance
- 🚶 Walking distance
- 📦 Batch processing (thousands of pairs)
- ⚡ Routing using OSRM (local)
- 🔁 Fully reproducible workflow (offline-first)

The solution is mainly designed for **research applications and geospatial analysis**, avoiding high costs associated with commercial APIs.

---

##  Motivation

Estimating distances between large volumes of geographic points using commercial services like Google Maps can be:

- 💸 Expensive (high costs per request)
- 🚫 Rate-limited
- 🔒 Non-reproducible

This project addresses these limitations by using:

- **OpenStreetMap (OSM)** → open geospatial data  
- **OSRM (Open Source Routing Machine)** → fast routing engine  
- **Python pipeline** → storage, orchestration and processing

---

##  Architecture

CEPs (Input) → Cleaning (Python) → Geocoding (Cache) → Pairs generation → OSRM engine → Parallel processing → Storage → Validation

---

##  Tech Stack

| Component        | Technology |
|----------------|----------|
| Language        | Python 3 |
| Routing Engine  | OSRM |
| Map Data        | OpenStreetMap |
| Data Processing | Pandas / NumPy |
| Storage         | Parquet / DuckDB |
| HTTP Requests   | Requests |
| Parallelism     | multiprocessing |

---

##  Installation

##### 1. Clone the repository

```bash
git clone https://github.com/errearanhas/cep-distance-analysis.git
cd cep-distance-analysis
```

##### 2. Create environment

```bash
python -m venv venv
source venv/bin/activate  # Linux / Mac
venv\Scripts\activate     # Windows
```

##### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

##  Team
<br>[Renato Aranha](https://errearanhas.github.io/)
<br>[Matheus Moura](https://ebape.fgv.br/en/people/matheus-moura)
<br>[Lars Norden](https://ebape.fgv.br/en/people/lars-norden)
