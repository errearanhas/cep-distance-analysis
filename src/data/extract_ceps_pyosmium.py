"""
Extrator de CEPs e Coordenadas do OpenStreetMap (OSM PBF)
========================================================

Este script lê um arquivo binário do OpenStreetMap (.osm.pbf), filtra os nós
que possuem a tag 'addr:postcode' dentro dos limites geográficos do Brasil,
calcula a média das coordenadas por CEP e salva o resultado em formato Parquet.

Exemplos de uso no terminal:
  1. Uso básico (salva no destino padrão 'data/raw/cep_latlon_osm.parquet'):
     python extract_ceps_pyosmium.py brazil-260427.osm.pbf

  2. Especificando um arquivo de saída customizado:
     python extract_ceps_pyosmium.py dados/sudeste.osm.pbf -o data/processed/ceps_sudeste.parquet

  3. Exibir esta ajuda:
     python extract_ceps_pyosmium.py -h
"""

import argparse
import os
import re
import sys
from pathlib import Path
import osmium
import pandas as pd
from tqdm import tqdm

DEFAULT_OUTPUT = "data/raw/cep_latlon_osm.parquet"


# -----------------------------
# Normalização de CEP
# -----------------------------
def normalize_cep(cep):
    if cep is None:
        return None
    cep = re.sub(r"\D", "", str(cep))
    if len(cep) != 8:
        return None
    return cep


# -----------------------------
# Handler OSM
# -----------------------------
class CEPHandler(osmium.SimpleHandler):
    def __init__(self, pbar=None):
        super().__init__()
        self.records = []
        self.pbar = pbar

    def node(self, n):
        if "addr:postcode" in n.tags:
            cep_raw = n.tags.get("addr:postcode")
            cep = normalize_cep(cep_raw)
            if cep is None:
                return

            lat = n.location.lat
            lon = n.location.lon

            # Valida bounding box aproximada do Brasil
            if not (-35 <= lat <= 5 and -75 <= lon <= -30):
                return

            self.records.append((cep, lat, lon))
            if self.pbar is not None:
                self.pbar.update(1)


# -----------------------------------
# Verifica metadados do arquivo PBF
# -----------------------------------
def get_reference(pbf_path):
    reader = osmium.io.Reader(pbf_path)
    header = reader.header()
    print("Metadados do arquivo PBF:")
    print("Data de referência:", header.get("osmosis_replication_timestamp"))
    print("Sequência de replicação:", header.get("osmosis_replication_sequence_number"))
    reader.close()


# -----------------------------
# Execução
# -----------------------------
def main(pbf_path, output_file=DEFAULT_OUTPUT):
    if not os.path.exists(pbf_path):
        raise FileNotFoundError(f"Arquivo PBF não encontrado: {pbf_path}")

    get_reference(pbf_path)

    print(f"📥 Lendo arquivo OSM: {pbf_path}...")

    with tqdm(desc="CEPs coletados", unit=" registros") as pbar:
        handler = CEPHandler(pbar=pbar)
        handler.apply_file(pbf_path, locations=True)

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

    output_dir = os.path.dirname(output_file)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    df_agg.to_parquet(output_file, index=False)
    print(f"💾 Salvo em {output_file}")


if __name__ == "__main__":

    # Configurar ambiente
    raiz_projeto = Path.cwd().parents[1]
    
    if str(raiz_projeto) not in sys.path:
        sys.path.insert(0, str(raiz_projeto))

    # Parser
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "pbf_path",
        type=str,
        help="Caminho para o arquivo .osm.pbf de entrada (ex: brazil-260427.osm.pbf)"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=DEFAULT_OUTPUT,
        help=f"Caminho para o arquivo Parquet de saída (padrão: {DEFAULT_OUTPUT})"
    )

    args = parser.parse_args()
    main(pbf_path=args.pbf_path, output_file=args.output)
