# Technical Documentation of the Dataset: Spatial and Road-Network Distance Matrices — Companies, Banking Institutions, and UPPs (Rio de Janeiro, Brazil)

---

## 1. Identification and General Context

* **Summary:** Distance matrices (Driving, Walking, and Great-Circle) from Pacifying Police Units (UPPs) to banking institutions and selected companies in the state of Rio de Janeiro, Brazil.
* **Authors:** Matheus Moura; Renato Aranha; Lars Norden
* **Contact:** matheus.moura@fgv.br
* **Version:** 1.0.0
* **Creation Date:** 2026-12-03
* **Geographic Coverage:** State of Rio de Janeiro, Brazil.
* **Temporal Coverage of Spatial Data (Road Network Graph):** OpenStreetMap Southeast Brazil snapshot (`26/Nov/2026` — file `sudeste-261129.osm.pbf`).

---

## 2. Overview of the Six Matrices

All matrices follow the format `N entities (rows) × 38 UPPs (columns)`, with the number of rows varying according to the group of entities analyzed and the distance metric used:

| File | Entities (Rows) | Distance Metric | Brief Description |
| :--- | :--- | :--- | :--- |
| `bank_upp_drive.parquet` | Banking Institutions | Road Network — Driving | Shortest path along the motor-vehicle road network (OSMnx/Dijkstra). |
| `bank_upp_walk.parquet` | Banking Institutions | Road Network — Walking | Shortest path along the pedestrian road network (OSMnx/Dijkstra). |
| `bank_upp_gc.parquet` | Banking Institutions | Geodesic — Great-Circle | Straight-line distance over the Earth's surface. |
| `comp_upp_drive.parquet` | Companies | Road Network — Driving | Shortest path along the motor-vehicle road network (OSMnx/Dijkstra). |
| `comp_upp_walk.parquet` | Companies | Road Network — Walking | Shortest path along the pedestrian road network (OSMnx/Dijkstra). |
| `comp_upp_gc.parquet` | Companies | Geodesic — Great-Circle | Straight-line distance over the Earth's surface. |

---

## 3. Methodology and Data Lineage

### 3.1. Primary Sources and Geolocation

1. **OpenStreetMap (OSM) Base Extraction:** Using the regional binary file `sudeste-261129.osm.pbf`, nodes containing the `addr:postcode` tag within the geographic boundaries of Brazil's Southeast region were extracted. For each unique postal code (CEP), a centroid was calculated as the arithmetic mean of its latitude and longitude coordinates. The resulting dataset was stored in Parquet format.
2. **Data Matching (Merge):** The original dataset containing the postal codes of companies and banking institutions was joined with the centroid lat/long dataset extracted from OSM to assign geographic coordinates to each record.
3. **External API Fallback:** Records whose postal codes were not found in the OpenStreetMap dataset were queried through the **CEP Aberto** API to supplement the geographic coordinates.

### 3.2. Distance Metric Computation

* **Road Network Distances (`drive` and `walk`):** Computed using the motor-vehicle and pedestrian road networks extracted from OpenStreetMap (`sudeste-261129.osm.pbf`) through `OSMnx`. Each point was associated with its nearest network node using `osmnx.nearest_nodes`, and the shortest path distances, in meters, were computed using Dijkstra's algorithm via `networkx.single_source_dijkstra_path_length`.
* **Geodesic Distance (`great_circle`):** Computed directly from latitude and longitude coordinates, in meters, using the Haversine formula, which accounts for the Earth's curvature. This metric serves as a spatial baseline that does not account for road network constraints.

### 3.3. Known Limitations and Potential Biases

* **Postal Code Centroid Aggregation:** Since geolocation is based on postal codes (CEPs), places sharing the same postal code are assigned identical geographic coordinates and, consequently, the same starting node in the road network graph.
* **OpenStreetMap Coverage in Informal Settlements:** OSM road networks may provide less detailed coverage of narrow passages and stairways within informal settlements (favelas) compared to the surrounding formal road network. This may lead to underestimation or minor variations in the computed routes.

---

## 4. Technical Information and Data Integrity (SHA-256)

| File | Dimensions (Rows × Columns) | File Size | SHA-256 Hash |
| :--- | :--- | :--- | :--- |
| `bank_upp_drive.parquet` | 1,648 × 38 | ~260 KB | `8dbd29d0a99eee8af5ea38bab5c7331d141a83cfd073987032566c004615711c` |
| `bank_upp_walk.parquet` | 1,648 × 38 | ~270 KB | `e17fec4cc1268bd00ac5bd3015a630a6e90d89a1c0f7399550b45ab366f56241` |
| `bank_upp_gc.parquet` | 1,648 × 38 | ~275 KB | `caebc05d37f69837b17312c4752110b5b63fe0cc824aa39c490b5beb0e8c23bc` |
| `comp_upp_drive.parquet` | 154,978 × 38 | ~12 MB | `69ad85e494050e5e85d26b1fa3b19cc6b8684174e4f7a440a43ddd79eea64f2f` |
| `comp_upp_walk.parquet` | 154,978 × 38 | ~12 MB | `e7a6c41fd3722231b2ea6ca11d43544329ed054b766433f0e9986a6a7bd47962` |
| `comp_upp_gc.parquet` | 154,978 × 38 | ~13 MB | `e0cb831e6a1c05aee9f7006f16c0c9554541055e7a07e1c0cae0eededa84ab8d` |

---

## 5. Governance, Privacy, and Usage

### 5.1. License

This dataset is distributed under the **Creative Commons Attribution 4.0 International (CC BY 4.0)** license. Users are permitted to share, adapt, and use the data for academic or commercial purposes, provided that appropriate credit is given to the authors.

### 5.2. Privacy and Regulatory Compliance (LGPD)

In accordance with Brazil's General Data Protection Law (Lei Geral de Proteção de Dados — LGPD, Law No. 13,709/2018), **this dataset does not contain personal or sensitive data**. Rows are indexed solely by sequential numeric identifiers, and the dataset exclusively contains the results of spatial distance calculations aggregated from postal codes associated with legal entities and public facilities.