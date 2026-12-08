# Documentação Técnica do Dataset: Matrizes de Distâncias Espaciais e Viárias — Empresas, Instituições Bancárias e UPPs (Rio de Janeiro, Brasil)

---

## 1. Identificação e Contexto Geral
* **Resumo:** Matrizes de distâncias (Driving, Walking e Great-Circle) de Unidades de Polícia Pacificadora (UPPs) para instituições bancárias e empresas selecionadas, no estado do Rio de Janeiro.
* **Autores:** Matheus Moura; Renato Aranha; Lars Norden
* **Contato:** matheus.moura@fgv.br
* **Versão:** 1.0.0
* **Data de Criação:** 2026-12-03
* **Cobertura Geográfica Utilizada no levantamento:** Estado do Rio de Janeiro, RJ, Brasil.
* **Recorte Temporal dos Dados Espaciais (Grafo da malha viária):** Snapshot OpenStreetMap Sudeste (`26/Nov/2026` — arquivo `sudeste-261129.osm.pbf`).

---

## 2. Visão Geral das 6 Matrizes

Todas as matrizes possuem o formato `N entidades (linhas) × 38 UPPs (colunas)`, variando conforme o grupo de entidades analisado e a métrica de distância:

| Arquivo | Entidades (Linhas) | Métrica de Distância | Descrição Rápida |
| :--- | :--- | :--- | :--- |
| `bank_upp_drive.parquet` | Instituições Bancárias | Viária — Carro (*Drive*) | Trajeto mínimo na malha viária veicular (OSMnx/Dijkstra). |
| `bank_upp_walk.parquet` | Instituições Bancárias | Viária — Pedestre (*Walk*) | Trajeto mínimo na malha viária pedestrianizada (OSMnx/Dijkstra). |
| `bank_upp_gc.parquet` | Instituições Bancárias | Geodésica (*Great-Circle*) | Distância em linha reta sobre a esfera terrestre |
| `comp_upp_drive.parquet` | Empresas | Viária — Carro (*Drive*) | Trajeto mínimo na malha viária veicular (OSMnx/Dijkstra). |
| `comp_upp_walk.parquet` | Empresas | Viária — Pedestre (*Walk*) | Trajeto mínimo na malha viária pedestrianizada (OSMnx/Dijkstra). |
| `comp_upp_gc.parquet` | Empresas | Geodésica (*Great-Circle*) | Distância em linha reta sobre a esfera terrestre |

---

## 3. Metodologia e Linhagem dos Dados

### 3.1. Fontes Primárias e Geolocalização
1. **Extração Base via OpenStreetMap (OSM):** A partir do arquivo binário regional `sudeste-261129.osm.pbf`, foram filtrados os nós (*nodes*) contendo a tag `addr:postcode` dentro dos limites geográficos da região Sudeste. Para cada CEP único, calculou-se o centroide (média das coordenadas de latitude e longitude), consolidado em formato Parquet.
2. **Pareamento (Merge):** A base original contendo os CEPs das empresas e instituições bancárias foi cruzada com a base de centroides de lat/long extraída do OSM para atribuição de latitude e longitude.
3. **Fallback via API Externa:** Os registros cujos CEPs não constavam na base do OpenStreetMap foram consultados via API do serviço **CEP Aberto** para complementação das coordenadas geográficas.

### 3.2. Cálculo das Métricas de Distância
* **Distâncias Viárias (`drive` e `walk`):** Extraídas das malhas viárias veicular e de pedestres do OpenStreetMap (`sudeste-261129.osm.pbf`) via `OSMnx`, associando cada ponto ao nó mais próximo (`osmnx.nearest_nodes`) e computando o caminho mínimo em metros via Dijkstra (`networkx.single_source_dijkstra_path_length`).
* **Distância Geodésica (`great_circle`):** Calculada diretamente a partir das coordenadas de latitude e longitude (em metros) considerando a curvatura terrestre (fórmula de Haversine), servindo como *baseline* espacial livre de impedimentos na malha viária.

### 3.3. Limitações e Vieses Conhecidos
* **Agregação por Centroide de CEP:** Como a geolocalização parte do CEP, estabelecimentos situados no mesmo código postal compartilham as mesmas coordenadas de origem e, consequentemente, o mesmo nó de partida no grafo.
* **Cobertura do OpenStreetMap em Áreas Informais:** A malha viária do OSM pode apresentar menor granularidade de becos, vielas e escadarias no interior de comunidades, em comparação às vias formais do entorno, o que pode subestimar ou alterar marginalmente os trajetos.

---

## 4. Informações Técnicas e Integridade (SHA-256)

| Arquivo | Dimensões (Linhas × Colunas) | Tamanho | Hash SHA-256 |
| :--- | :--- | :--- | :--- |
| `bank_upp_drive.parquet` | 1648 × 38 | ~260 KB | `8dbd29d0a99eee8af5ea38bab5c7331d141a83cfd073987032566c004615711c` |
| `bank_upp_walk.parquet` | 1648 × 38 | ~270 KB | `e17fec4cc1268bd00ac5bd3015a630a6e90d89a1c0f7399550b45ab366f56241` |
| `bank_upp_gc.parquet` | 1648 × 38 | ~275 KB | `caebc05d37f69837b17312c4752110b5b63fe0cc824aa39c490b5beb0e8c23bc` |
| `comp_upp_drive.parquet` | 154978 x 38 | ~12 MB | `69ad85e494050e5e85d26b1fa3b19cc6b8684174e4f7a440a43ddd79eea64f2f`|
| `comp_upp_walk.parquet` | 154978 x 38 | ~12 MB | `e7a6c41fd3722231b2ea6ca11d43544329ed054b766433f0e9986a6a7bd47962` |
| `comp_upp_gc.parquet` | 154978 x 38 | ~13 MB | `e0cb831e6a1c05aee9f7006f16c0c9554541055e7a07e1c0cae0eededa84ab8d` |

---

## 5. Governança, Privacidade e Uso
### 5.1. Licença
Este conjunto de dados é disponibilizado sob a licença **Creative Commons Attribution 4.0 International (CC-BY-4.0)**. É permitido compartilhar, adaptar e utilizar os dados para fins acadêmicos ou comerciais, desde que seja atribuído o devido crédito aos autores.

### 5.2. Privacidade e Conformidade (LGPD)
Em conformidade com a Lei Geral de Proteção de Dados (Lei nº 13.709/2018), **este dataset não contém dados pessoais ou sensíveis**. As linhas são indexadas apenas por sequência numérica e o conteúdo representa exclusivamente o resultado do cáluclo de distâncias espaciais agregadas a partir de códigos postais de pessoas jurídicas e equipamentos públicos.