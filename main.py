import time
import plotly.graph_objects as go

import data_processor

PATH = "08_network_flows.csv"
# test alternative files
#PATH = "small_network_flows.csv" # 30 rows
#PATH = "big_network_flows.csv" # 11M rows

LINKS = [
    (2, 4),  # source_ip -> protocol
    (4, 5),  # protocol -> destination_port
    (5, 3),  # destination_port -> destination_ip

    # (3,5) # destination_ip -> destination_port
]

COUNTER_KEY = 6  # bytes_transferred

COLUMNS_IN_FILE = 7

SKIP_HEADER = "flow_id"


def parse_flow_data(
        path: str,
        links = None,
        counter_key: int = COUNTER_KEY,
        columns_in_file: int = COLUMNS_IN_FILE,
        skip_header: str = SKIP_HEADER,
) -> tuple[dict[tuple[str, str], float], float]:
    """Parse network flow logs and return aggregated results along with elapsed time."""
    if links is None:
        links = LINKS

    start = time.perf_counter()
    results = data_processor.parse(path, links, columns_in_file, counter_key, skip_header)
    elapsed = time.perf_counter() - start
    return results, elapsed


def build_sankey_data(
        results: dict[tuple[str, str], float],
) -> tuple[list[str], list[int], list[int], list[float]]:
    """Convert flow link totals into node labels and source/target index lists."""
    node_names = sorted({node_name for pair in results for node_name in pair})
    indexes = {name: index for index, name in enumerate(node_names)}

    src = [indexes[source] for source, _ in results]
    targ = [indexes[target] for _, target in results]
    values = list(results.values())

    src = []
    targ = []
    for f, t in results:
        src.append(indexes[f])
        targ.append(indexes[t])
    return node_names, src, targ, values


def create_sankey_figure(
        path: str,
        results: dict[tuple[str, str], float],
        elapsed: float,
) -> go.Figure:
    """Create a Plotly Sankey figure from aggregated network flow data."""
    node_names, src, targ, values = build_sankey_data(results)

    fig = go.Figure(
        go.Sankey(
            node=dict(
                label=node_names,
                pad=8,
                thickness=15,
            ),
            link=dict(
                source=src,
                target=targ,
                value=values,
            ),
        )
    )

    fig.update_layout(
        title_text=f"Network flow. File: {path}. Parsing took {elapsed:.3f} s",
        font_size=10,
    )
    return fig


def main() -> None:
    results, elapsed = parse_flow_data(PATH)
    fig = create_sankey_figure(PATH, results, elapsed)
    fig.show()


if __name__ == "__main__":
    main()
