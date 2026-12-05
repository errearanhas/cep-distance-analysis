# Distâncias geográficas em linha reta

import numpy as np
import osmnx as ox
ox.settings.use_cache = True

# https://github.com/gboeing/osmnx-examples/tree/main/notebooks

def great_circle_matrix(
    origins,
    destinations,
    lat_col="lat",
    lon_col="lon",
):
    """
    Calcula a matriz de distâncias geográficas entre duas coleções de pontos, utilizando a distância great-circle.

    Returns
    -------
    np.ndarray
        Matriz de distâncias em metros:
        (n_origins, n_destinations)
    """

    n_origins = len(origins)
    n_destinations = len(destinations)

    distances = np.full(
        (n_origins, n_destinations),
        np.nan,
        dtype=float,
    )

    for j, (_, destination) in enumerate(destinations.iterrows()):

        distances[:, j] = ox.distance.great_circle(
            lat1=origins[lat_col].to_numpy(),
            lon1=origins[lon_col].to_numpy(),
            lat2=destination[lat_col],
            lon2=destination[lon_col],
        )

    return distances
