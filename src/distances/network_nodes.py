import osmnx as ox
import pandas as pd

ox.settings.use_cache = True

# https://github.com/gboeing/osmnx-examples/tree/main/notebooks

def add_nearest_nodes(
    gdf: pd.DataFrame,
    graph,
    node_col: str,
    lat_col: str = "lat",
    lon_col: str = "lon",
) -> pd.DataFrame:
    """
    Associate each geographic point with its nearest graph node.

    - A função recebe qualquer DataFrame, seja de empresas, bancos ou UPPs.
    - Recebe qualquer grafo, seja driving ou walking.
    - Não modifica o DataFrame original.
    - Preserva registros sem coordenadas, atribuindo NA ao nó correspondente.
    - Evita executar nearest_nodes para coordenadas ausentes.
    
    Parameters
    ----------
    gdf : pd.DataFrame
        DataFrame containing geographic coordinates.
    graph : networkx.MultiDiGraph
        Street network graph.
    node_col : str
        Name of the column where nearest node IDs will be stored.
    lat_col : str, default="lat"
        Latitude column.
    lon_col : str, default="lon"
        Longitude column.

    Returns
    -------
    pd.DataFrame
        Copy of the input DataFrame with the nearest node IDs.
    """
    result = gdf.copy()

    valid_coords = result[[lat_col, lon_col]].notna().all(axis=1)

    result[node_col] = pd.NA

    if not valid_coords.any():
        return result

    result.loc[valid_coords, node_col] = ox.nearest_nodes(
        graph,
        X=result.loc[valid_coords, lon_col],
        Y=result.loc[valid_coords, lat_col],
    )

    return result
