import time
import plotly.graph_objects as go

import data_processor

PATH = "../08_network_flows.csv"
# test alternative files
#PATH = "../small_network_flows.csv" # 30 rows
#PATH = "../big_network_flows.csv" # 11M rows

LINKS = [
    (2, 4),  # source_ip -> protocol
    (4, 5),  # protocol -> destination_port
    (5, 3),  # destination_port -> destination_ip
]

COUNTER_KEY = 6  # bytes_transferred

COLUMNS_IN_FILE = 7

SKIP_HEADER = "flow_id"

FILTERS = [
    # (5, "53") # (column, value)
]


def parse_flow_data(
        path: str,
        links = None,
        counter_key: int = COUNTER_KEY,
        columns_in_file: int = COLUMNS_IN_FILE,
        skip_header: str = SKIP_HEADER,
        filters = None
) -> tuple[dict[tuple[str, str], float], float]:
    """Parse network flow logs and return aggregated results along with elapsed time."""
    if links is None:
        links = LINKS

    if filters is None:
        filters = FILTERS

    start = time.perf_counter()
    results = data_processor.parse(path, links, columns_in_file, counter_key, skip_header, filters)
    elapsed = time.perf_counter() - start
    return results, elapsed


def build_sankey_data(
        results: dict[tuple[str, str], float],
) -> tuple[list[str], list[int], list[int], list[float]]:
    """Convert flow link totals into node labels and source/target index lists."""
    node_names = sorted({node_name for pair in results for node_name in pair})
    indexes = {name: index for index, name in enumerate(node_names)}

    values = list(results.values())

    src = []
    targ = []
    for f, t in results:
        src.append(indexes[f])
        targ.append(indexes[t])

    return node_names, src, targ, values

def node_totals(results):
    inbound = {}
    outbound = {}

    for (source, target), v in results.items():
        outbound[source] = outbound.get(source, 0) + v
        inbound[target] = inbound.get(target, 0) + v

    names = set(inbound).union(outbound)

    res = {}
    for n in names:
        res[n] = max( inbound.get(n, 0), outbound.get(n, 0) )

    return res

def toHumanValues(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000:
            if  unit == "B":
                return f"{n:.0f} B"
            else:
                return f"{n:.2f} {unit}"

        n /= 1000

    return f"{n:.2f} PB"

def create_sankey_figure(
        path: str,
        results: dict[tuple[str, str], float],
        elapsed: float,
) -> go.Figure:
    """Create a Plotly Sankey figure from aggregated network flow data."""

    node_names, src, targ, values = build_sankey_data(results)

    total = sum(values) / len(LINKS)
    totals = node_totals(results)

    labels = []
    for name in node_names:
        labels.append( f"{name}  {toHumanValues(totals[name])} ({totals[name] / total:.2%})" )

    fig = go.Figure(
        go.Sankey(
            node=dict(
                label=labels,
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
