import duckdb
import pandas as pd
import re
from typing import Optional

# -------------------------------------
# CONFIG
# -------------------------------------
DB_PATH = "data/cache/cep_cache.duckdb"
OSM_BASE_PATH = "data/raw/cep_latlon_osm.parquet"


# -------------------------------------
# Normalização de CEP
# -------------------------------------
def normalize_cep(cep) -> Optional[str]:
    if pd.isna(cep):
        return None

    cep = str(cep)
    cep = cep.split(".")[0]
    cep = re.sub(r"\D", "", cep)

    if len(cep) != 8:
        return None

    return cep


# -------------------------------------
# Inicializar banco
# -------------------------------------
def init_db():
    con = duckdb.connect(DB_PATH)

    con.execute("""
        CREATE TABLE IF NOT EXISTS cep_cache (
            cep VARCHAR PRIMARY KEY,
            lat DOUBLE,
            lon DOUBLE,
            source VARCHAR
        )
    """)

    return con


# -------------------------------------
# Carregar base OSM (uma vez só)
# -------------------------------------
def load_osm_base():
    df = pd.read_parquet(OSM_BASE_PATH)
    df["cep"] = df["cep"].astype(str).str.zfill(8)
    return df.set_index("cep")


# -------------------------------------
# Geocodificação principal
# -------------------------------------
def geocode_ceps(df: pd.DataFrame, cep_col="cep") -> pd.DataFrame:
    con = init_db()

    print("📥 Carregando base OSM...")
    osm_base = load_osm_base()

    df = df.copy()
    df["cep_clean"] = df[cep_col].apply(normalize_cep)

    ceps = df["cep_clean"].dropna().unique()

    print(f"🔍 CEPs únicos: {len(ceps)}")

    # -------------------------------------
    # Buscar no cache
    # -------------------------------------
    cached = con.execute(f"""
        SELECT cep, lat, lon
        FROM cep_cache
        WHERE cep IN ({','.join(['?'] * len(ceps))})
    """, ceps.tolist()).fetchdf()

    cache_map = cached.set_index("cep")[["lat", "lon"]].to_dict("index")

    print(f"⚡ Cache hits: {len(cache_map)}")

    results = {}

    # -------------------------------------
    # Lookup
    # -------------------------------------
    for cep in ceps:
        # 1. cache
        if cep in cache_map:
            results[cep] = (*cache_map[cep].values(), "cache")
            continue

        # 2. OSM base
        if cep in osm_base.index:
            row = osm_base.loc[cep]
            lat, lon = row["lat"], row["lon"]

            # salva no cache
            con.execute("""
                INSERT OR REPLACE INTO cep_cache VALUES (?, ?, ?, ?)
            """, [cep, lat, lon, "osm"])

            results[cep] = (lat, lon, "osm")
            continue

        # 3. não encontrado
        results[cep] = (None, None, "missing")

    # -------------------------------------
    # Mapear de volta
    # -------------------------------------
    df["lat"] = df["cep_clean"].map(lambda c: results.get(c, (None, None, None))[0])
    df["lon"] = df["cep_clean"].map(lambda c: results.get(c, (None, None, None))[1])
    df["geo_source"] = df["cep_clean"].map(lambda c: results.get(c, (None, None, None))[2])

    # -------------------------------------
    # Qualidade
    # -------------------------------------
    df["geo_status"] = df["lat"].notna()

    coverage = df["geo_status"].mean()

    print(f"\n📊 Cobertura: {coverage:.2%}")

    con.close()

    return df
