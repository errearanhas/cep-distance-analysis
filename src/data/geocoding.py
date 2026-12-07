import os
import re
from typing import Optional
import duckdb
import pandas as pd

# -------------------------------------
# CONFIG
# -------------------------------------
DB_PATH = "../../data/cache/cep_cache.duckdb"
OSM_BASE_PATH = "../../data/raw/cep_latlon_osm.parquet"


# -------------------------------------
# Normalização de CEP
# -------------------------------------
def normalize_cep(cep) -> Optional[str]:
    if pd.isna(cep):
        return None

    digits = re.sub(r"\D", "", str(cep).strip().split(".")[0])

    # Descarta vazios, zeros puros ("0", "00000000") ou tamanhos fora de 7-8 dígitos
    if not digits or set(digits) == {"0"} or len(digits) < 7 or len(digits) > 8:
        return None

    if len(digits) == 7:
        # Prefixo 1xxxx-xxx pertence a SP (01xxx-xxx) -> completa zero à esquerda
        if digits.startswith("1"):
            return digits.zfill(8)
        # Prefixos 2 a 9 (RJ, MG, PE, etc.) -> zero truncado à direita no ESTBAN antigo
        return digits.ljust(8, "0")

    return digits


def normalize_cep_series(series: pd.Series) -> pd.Series:
    """Versão vetorizada e segura para Series do Pandas (preserva NaN/None)."""
    cleaned = (
        series.dropna()
        .astype(str)
        .str.strip()
        .str.split(".")
        .str[0]
        .str.replace(r"\D", "", regex=True)
    )

    # Descarta zeros puros ("0", "00000000") e tamanhos menores que 7 ou maiores que 8
    is_not_zero = cleaned.str.strip("0") != ""
    valid_len = cleaned.str.len().between(7, 8)
    valid = cleaned.where(is_not_zero & valid_len).dropna()

    # Trata casos de 7 dígitos:
    # - Começando com '1' (SP: 01xxx-xxx) -> zero à esquerda
    # - Começando com '2' a '9' (RJ, PE, etc.) -> zero truncado à direita
    is_len_7 = valid.str.len() == 7
    starts_with_1 = valid.str.startswith("1")

    valid = valid.where(~(is_len_7 & starts_with_1), valid.str.zfill(8))
    valid = valid.where(~(is_len_7 & ~starts_with_1), valid.str.ljust(8, "0"))

    return valid.reindex(series.index)



# -------------------------------------
# Inicializar banco
# -------------------------------------
def init_db(db_path: str = DB_PATH) -> duckdb.DuckDBPyConnection:
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    con = duckdb.connect(db_path)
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
# Geocodificação principal
# -------------------------------------
def geocode_ceps(
    df: pd.DataFrame,
    cep_col: str = "cep",
    osm_path: str = OSM_BASE_PATH,
    db_path: str = DB_PATH
) -> pd.DataFrame:
    df = df.copy()
    df["cep_clean"] = normalize_cep_series(df[cep_col])
    unique_ceps = df["cep_clean"].dropna().unique()

    print(f"🔍 CEPs únicos no dataset: {len(df[cep_col])}")
    print(f"🔍 CEPs únicos válidos no dataset: {len(unique_ceps)}")

    if len(unique_ceps) == 0:
        df["lat"] = None
        df["lon"] = None
        df["geo_source"] = "missing"
        df["geo_status"] = False
        return df

    con = init_db(db_path)

    # 1. Busca em lote no Cache via JOIN (sem limite de parâmetros IN)
    ceps_df = pd.DataFrame({"cep": unique_ceps})
    con.register("target_ceps", ceps_df)

    cached_df = con.execute("""
        SELECT c.cep, c.lat, c.lon, 'cache' AS geo_source
        FROM cep_cache c
        INNER JOIN target_ceps t ON c.cep = t.cep
    """).fetchdf()

    print(f"⚡ Cache hits: {len(cached_df)}")

    # 2. Identifica o que faltou no cache e busca no Parquet do OSM direto via DuckDB
    missing_after_cache = set(unique_ceps) - set(cached_df["cep"])

    if missing_after_cache and os.path.exists(osm_path):
        print("📥 Consultando base OSM para CEPs fora do cache...")
        missing_df = pd.DataFrame({"cep": list(missing_after_cache)})
        con.register("missing_ceps", missing_df)

        osm_hits_df = con.execute(f"""
            SELECT 
                LPAD(CAST(o.cep AS VARCHAR), 8, '0') AS cep,
                o.lat,
                o.lon,
                'osm' AS source
            FROM read_parquet('{osm_path}') o
            INNER JOIN missing_ceps m 
                ON LPAD(CAST(o.cep AS VARCHAR), 8, '0') = m.cep
        """).fetchdf()

        # Persiste novos hits do OSM no cache em uma única operação em lote
        if not osm_hits_df.empty:
            con.register("new_osm_hits", osm_hits_df)
            con.execute("""
                INSERT OR REPLACE INTO cep_cache (cep, lat, lon, source)
                SELECT cep, lat, lon, source FROM new_osm_hits
            """)
            print(f"📍 Novos CEPs encontrados no OSM e salvos no cache: {len(osm_hits_df)}")

        osm_hits_df = osm_hits_df.rename(columns={"source": "geo_source"})
        lookup_df = pd.concat([cached_df, osm_hits_df], ignore_index=True)
    else:
        lookup_df = cached_df

    con.close()

    # 3. Merge vetorizado de volta no DataFrame original
    lookup_df = lookup_df.drop_duplicates(subset=["cep"])
    df = df.merge(lookup_df, left_on="cep_clean", right_on="cep", how="left", suffixes=("", "_lookup"))
    if "cep_lookup" in df.columns:
        df = df.drop(columns=["cep_lookup"])

    df["geo_source"] = df["geo_source"].fillna("missing")
    df["geo_status"] = df["lat"].notna()

    print(f"📊 Cobertura: {df['geo_status'].mean():.2%}\n")
    return df


# -------------------------------------
# Enriquecimento com CEP Aberto
# -------------------------------------
def enrich_missing_with_cep_aberto(
    df: pd.DataFrame,
    csv_path: str,
    persist_cache: bool = True,
    db_path: str = DB_PATH
) -> pd.DataFrame:
    df = df.copy()
    ext = pd.read_csv(csv_path, dtype=str)

    required_cols = ["cep_consultado", "latitude", "longitude"]
    missing_cols = [c for c in required_cols if c not in ext.columns]
    if missing_cols:
        raise ValueError(f"CSV não contém colunas obrigatórias: {missing_cols}")

    # Garante que AMBAS as chaves de merge sejam string normalizada (8 dígitos)
    df["cep_clean"] = normalize_cep_series(df["cep_clean"])
    ext["cep_consultado"] = normalize_cep_series(ext["cep_consultado"])

    # Converte lat/lon para float de forma segura
    ext["lat_new"] = pd.to_numeric(ext["latitude"], errors="coerce")
    ext["lon_new"] = pd.to_numeric(ext["longitude"], errors="coerce")

    ext = (
        ext[["cep_consultado", "lat_new", "lon_new"]]
        .dropna()
        .drop_duplicates(subset=["cep_consultado"])
    )

    df = df.merge(ext, left_on="cep_clean", right_on="cep_consultado", how="left")

    mask = (df["geo_source"] == "missing") & (df["lat_new"].notna())
    updated = int(mask.sum())

    df.loc[mask, "lat"] = df.loc[mask, "lat_new"]
    df.loc[mask, "lon"] = df.loc[mask, "lon_new"]
    df.loc[mask, "geo_source"] = "base_cep_aberto"
    df.loc[mask, "geo_status"] = True

    # Persiste em lote no DuckDB
    if persist_cache and updated > 0:
        con = init_db(db_path)
        to_cache = (
            df.loc[mask, ["cep_clean", "lat", "lon"]]
            .drop_duplicates(subset=["cep_clean"])
            .assign(source="base_cep_aberto")
        )
        con.register("new_cep_aberto", to_cache)
        con.execute("""
            INSERT OR REPLACE INTO cep_cache (cep, lat, lon, source)
            SELECT cep_clean, lat, lon, source FROM new_cep_aberto
        """)
        con.close()

    df = df.drop(columns=["cep_consultado", "lat_new", "lon_new"], errors="ignore")

    print(f"✅ CEPs enriquecidos via CEP Aberto: {updated}")
    print(f"📊 Cobertura final: {df['geo_status'].mean():.2%}")

    return df
