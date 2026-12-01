import osmium
import pandas as pd
import re
from tqdm import tqdm


OUTPUT_FILE = "data/raw/cep_latlon_osm.parquet"


# -----------------------------
# Normalização de CEP
# -----------------------------
def normalize_cep(cep):
    if cep is None:
        return None

    cep = str(cep)
    cep = re.sub(r"\D", "", cep)

    if len(cep) != 8:
        return None

    return cep


# -----------------------------
# Handler OSM
# -----------------------------
class CEPHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.records = []

    def node(self, n):
        if 'addr:postcode' in n.tags:
            cep_raw = n.tags.get('addr:postcode')
            cep = normalize_cep(cep_raw)

            if cep is None:
                return

            lat = n.location.lat
            lon = n.location.lon

            # valida Brasil approx
            if not (-35 <= lat <= 5 and -75 <= lon <= -30):
                return

            self.records.append((cep, lat, lon))



# -----------------------------------
# verifica metadados do arquivo PBF
# -----------------------------------
def get_reference(pbf_path=None):
    if pbf_path is None:
        pbf_path = "brazil-260427.osm.pbf" 
    
    reader = osmium.io.Reader(pbf_path)
    
    header = reader.header()
    
    print("Data de referência:", header.get("osmosis_replication_timestamp"))
    print("Sequência de replicação:", header.get("osmosis_replication_sequence_number"))
    
    reader.close()



# -----------------------------
# Execução
# -----------------------------
def main():
    print("📥 Lendo arquivo OSM...")

    handler = CEPHandler()
    handler.apply_file("brazil-260427.osm.pbf", locations=True)

    print(f"📊 Registros coletados: {len(handler.records)}")

    df = pd.DataFrame(handler.records, columns=["cep", "lat", "lon"])

    print("🧹 Limpando e agregando...")

    df_agg = (
        df.groupby("cep")
        .agg(
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            n_points=("cep", "count")
        )
        .reset_index()
    )

    print(f"📍 CEPs únicos: {len(df_agg)}")

    df_agg.to_parquet(OUTPUT_FILE, index=False)

    print(f"💾 Salvo em {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
