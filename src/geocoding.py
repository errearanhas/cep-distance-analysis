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

    print(f"🔍 CEPs únicos no dataset fornecido: {len(ceps)}")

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

    print(f"📊 Cobertura: {coverage:.2%}\n")

    con.close()

    return df


def enrich_missing_with_cep_aberto(
    df: pd.DataFrame,
    csv_path: str,
    persist_cache: bool = True
) -> pd.DataFrame:
    """
    Enriquece linhas com geo_source='missing' usando resultados
    previamente consultados na API CEP Aberto.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame resultante de geocode_ceps().
    csv_path : str
        Caminho para CSV contendo resultados da API CEP Aberto.
    persist_cache : bool
        Se True, salva novos CEPs no cache DuckDB.

    Returns
    -------
    pd.DataFrame
        DataFrame atualizado.
    """

    df = df.copy()

    # -------------------------------------
    # carregar csv CEP Aberto
    # -------------------------------------
    ext = pd.read_csv(csv_path)

    required_cols = ["cep_consultado", "latitude", "longitude"]

    missing_cols = [c for c in required_cols if c not in ext.columns]
    if missing_cols:
        raise ValueError(
            f"CSV não contém colunas obrigatórias: {missing_cols}"
        )

    # -------------------------------------
    # normalizar CEP
    # -------------------------------------
    def normalize_cep(series):
        return (
            series
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .str.replace(r"\D", "", regex=True)
            .str.zfill(8)
        )
    
    # ext["cep_consultado"] = (
    #     ext["cep_consultado"]
    #     .astype(str)
    #     .str.replace(".0", "", regex=False)
    #     .str.zfill(8)
    # )

    ext = ext.rename(
        columns={
            "latitude": "lat_new",
            "longitude": "lon_new"
        }
    )

    ext = ext[
        ["cep_consultado", "lat_new", "lon_new"]
    ].dropna()
    
                              
    # -------------------------------------
    # merge
    # -------------------------------------
    df["cep_clean"] = normalize_cep(df["cep_clean"])
    ext["cep_consultado"] = normalize_cep(ext["cep_consultado"])

    df = df.merge(
        ext,
        left_on="cep_clean",
        right_on="cep_consultado",
        how="left"
    )
    
    df = df.drop_duplicates()

    # -------------------------------------
    # atualizar apenas missings
    # -------------------------------------
    mask = (
        df["geo_source"] == "missing"
    ) & (
        df["lat_new"].notna()
    )

    updated = mask.sum()

    df.loc[mask, "lat"] = df.loc[mask, "lat_new"]
    df.loc[mask, "lon"] = df.loc[mask, "lon_new"]
    df.loc[mask, "geo_source"] = "base_cep_aberto"
    df.loc[mask, "geo_status"] = True

    # -------------------------------------
    # persistir cache
    # -------------------------------------
    if persist_cache and updated > 0:
        con = duckdb.connect(DB_PATH)

        rows = df.loc[mask, ["cep_clean", "lat", "lon"]].drop_duplicates()

        for row in rows.itertuples(index=False):
            con.execute("""
                INSERT OR REPLACE INTO cep_cache
                VALUES (?, ?, ?, ?)
            """, [
                row.cep_clean,
                row.lat,
                row.lon,
                "base_cep_aberto"
            ])

        con.close()

    # -------------------------------------
    # limpeza
    # -------------------------------------
    df = df.drop(
        columns=[
            "cep_consultado",
            "lat_new",
            "lon_new"
        ],
        errors="ignore"
    )

    print(f"✅ CEPs enriquecidos via CEP Aberto: {updated}")
    print(f"📊 Cobertura final: {df['geo_status'].mean():.2%}")

    return df