import os
import re
import sys
from pathlib import Path
import time
import pandas as pd
import requests
from tqdm import tqdm


def _limpar_cep_str(valor) -> str | None:
    if pd.isna(valor):
        return None
    digits = re.sub(r"\D", "", str(valor).strip().split(".")[0])

    if not digits or set(digits) == {"0"} or len(digits) < 7 or len(digits) > 8:
        return None

    if len(digits) == 7:
        if digits.startswith("1"):
            return digits.zfill(8)
        return digits.ljust(8, "0")

    return digits


def _auditar_ceps_pendentes(df: pd.DataFrame, raw_col: str = "cep", clean_col: str = "cep_clean") -> None:
    """Exibe diagnóstico entre a coluna bruta e a coluna limpa para CEPs pendentes."""
    pendentes = df[(df["geo_source"] == "missing") & (df["lat"].isna())]

    if raw_col in pendentes.columns and clean_col in pendentes.columns:
        print(f"🔎 Auditoria de CEPs pendentes:")
        print(f"   • Brutos únicos ({raw_col}): {pendentes[raw_col].nunique()}")
        print(f"   • Limpos únicos ({clean_col}): {pendentes[clean_col].nunique()}")

        invalidos = (
            pendentes[pendentes[raw_col].notna() & pendentes[clean_col].isna()][[raw_col]]
            .drop_duplicates()
        )
        if not invalidos.empty:
            print(f"   ❌ CEPs inválidos descartados ({len(invalidos)}): {invalidos[raw_col].tolist()}")

        duplicados_formato = (
            pendentes.dropna(subset=[clean_col])
            .groupby(clean_col)[raw_col]
            .unique()
        )
        colapsados = duplicados_formato[duplicados_formato.str.len() > 1]
        if not colapsados.empty:
            print(f"   🔄 Formatos brutos colapsados no mesmo CEP ({len(colapsados)}):")
            for cep_limpo, brutos in colapsados.items():
                print(f"      - {cep_limpo}: {list(brutos)}")


def consultar_cep_aberto(
    df: pd.DataFrame,
    token: str,
    raw_cep_col: str = "cep",
    cep_col: str = "cep_clean",
    output_csv: str = "data/raw/cep_aberto_resultados.csv",
    sleep_seconds: float = 1.1,
    max_requests: int | None = None,
    proxies: dict | None = None
) -> pd.DataFrame:
    """
    Consulta CEPs com geo_source == 'missing' na API v3 do CEP Aberto,
    com deduplicação e salvamento incremental em CSV.
    """

    df = df.copy()

    # Configurar ambiente
    raiz_projeto = Path.cwd().parents[1]
    
    if str(raiz_projeto) not in sys.path:
        sys.path.insert(0, str(raiz_projeto))
    
    # Garante que cep_clean esteja atualizado com a regra de normalização
    if cep_col not in df.columns and raw_cep_col in df.columns:
        df[cep_col] = df[raw_cep_col].apply(_limpar_cep_str)
    else:
        df[cep_col] = df[cep_col].apply(_limpar_cep_str)

    # Executa auditoria antes de iniciar as consultas
    _auditar_ceps_pendentes(df, raw_col=raw_cep_col, clean_col=cep_col)

    ceps_pendentes = (
        df.loc[(df["geo_source"] == "missing") & (df["lat"].isna()), cep_col]
        .dropna()
        .drop_duplicates()
        .tolist()
    )

    # Limpa erros anteriores para reconsultar e pula CEPs já resolvidos
    if os.path.exists(output_csv):
        df_existente = pd.read_csv(output_csv, dtype=str)
        if "erro" in df_existente.columns:
            df_validos = df_existente[df_existente["erro"].isna() | (df_existente["erro"] == "not_found")]
            df_validos.to_csv(output_csv, index=False)
        else:
            df_validos = df_existente

        ja_consultados = set(df_validos["cep_consultado"].apply(_limpar_cep_str).dropna())
        ceps_pendentes = [c for c in ceps_pendentes if c not in ja_consultados]
        print(f"♻️ {len(ja_consultados)} CEPs válidos já no CSV (pulando).")

    if max_requests is not None:
        ceps_pendentes = ceps_pendentes[:max_requests]

    print(f"🌐 CEPs únicos a consultar na API: {len(ceps_pendentes)}")
    if not ceps_pendentes:
        return pd.read_csv(output_csv, dtype=str) if os.path.exists(output_csv) else pd.DataFrame()

    os.makedirs(os.path.dirname(output_csv) or ".", exist_ok=True)

    session = requests.Session()
    session.headers.update({"Authorization": f"Token token={token}"})
    if proxies:
        session.proxies.update(proxies)

    novos_resultados = []

    for i, cep in enumerate(tqdm(ceps_pendentes, desc="Consultando CEP Aberto"), start=1):
        url = f"https://www.cepaberto.com/api/v3/cep?cep={cep}"

        try:
            response = session.get(url, timeout=15)

            if response.status_code == 200:
                data = response.json()
                if data:
                    data["cep_consultado"] = cep
                    novos_resultados.append(data)
                else:
                    novos_resultados.append({"cep_consultado": cep, "erro": "not_found"})

            elif response.status_code in (401, 429):
                print(f"\n⚠️ Parando execução: HTTP {response.status_code}.")
                break
            else:
                novos_resultados.append({"cep_consultado": cep, "erro": str(response.status_code)})

        except requests.RequestException as e:
            novos_resultados.append({"cep_consultado": cep, "erro": str(e)})

        if i % 50 == 0 and novos_resultados:
            _salvar_incremental(novos_resultados, output_csv)
            novos_resultados.clear()

        time.sleep(sleep_seconds)

    if novos_resultados:
        _salvar_incremental(novos_resultados, output_csv)

    return pd.read_csv(output_csv, dtype=str) if os.path.exists(output_csv) else pd.DataFrame()


def _salvar_incremental(registros: list[dict], csv_path: str) -> None:
    df_batch = pd.json_normalize(registros)
    if os.path.exists(csv_path):
        df_antigo = pd.read_csv(csv_path, dtype=str)
        df_final = pd.concat([df_antigo, df_batch], ignore_index=True)
    else:
        df_final = df_batch
    df_final.to_csv(csv_path, index=False)
