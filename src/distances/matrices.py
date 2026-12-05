import pandas as pd


def distance_dataframe(
    distances,
    origins,
    destinations,
    origin_id,
    destination_id,
):
    """
    Converte uma matriz de distâncias em DataFrame, utilizando identificadores nas linhas e colunas.
    """

    output_df = pd.DataFrame(
        distances,
        index=origins[origin_id].to_numpy(),
        columns=destinations[destination_id].to_numpy(),
    ) 
    return output_df
