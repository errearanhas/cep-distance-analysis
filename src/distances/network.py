import networkx as nx
import numpy as np


def network_distance_matrix(
    graph,
    origin_nodes,
    destination_nodes,
    weight="length",
):
    """
    Calcula distâncias pela rede viária no sentido origem -> destino.
    Escolhe automaticamente o menor loop (origens ou destinos) para máxima performance.
    """
    origin_nodes = list(origin_nodes)
    destination_nodes = list(destination_nodes)

    n_origins = len(origin_nodes)
    n_destinations = len(destination_nodes)

    distances = np.full((n_origins, n_destinations), np.nan, dtype=float)

    # Caso 1: Menos origens que destinos (ex: 38 UPPs -> 1.648 Bancos)
    # Roda direto no grafo original sem precisar inverter!
    if n_origins <= n_destinations:
        for i, origin_node in enumerate(origin_nodes):
            if origin_node not in graph:
                continue

            lengths = nx.single_source_dijkstra_path_length(
                graph,
                source=origin_node,
                weight=weight,
            )

            distances[i, :] = [
                lengths.get(dest_node, np.nan)
                for dest_node in destination_nodes
            ]

    # Caso 2: Mais origens que destinos (ex: 1.648 Bancos -> 38 UPPs)
    # Inverte o grafo para iterar apenas sobre os destinos
    else:
        graph_search = (
            graph.reverse(copy=False)
            if graph.is_directed()
            else graph
        )

        for j, destination_node in enumerate(destination_nodes):
            if destination_node not in graph_search:
                continue

            lengths = nx.single_source_dijkstra_path_length(
                graph_search,
                source=destination_node,
                weight=weight,
            )

            distances[:, j] = [
                lengths.get(orig_node, np.nan)
                for orig_node in origin_nodes
            ]

    return distances
