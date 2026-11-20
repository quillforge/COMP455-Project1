import time

import data_processor
import plotly.graph_objects as go


def main():
    start = time.perf_counter()

    path = "08_network_flows.csv"

    # tests
    # path = "big_network_flows.csv"
    # path = "small_network_flows.csv"

    skip_header = "flow_id"

    links = [
        (2, 4),  # source_ip -> protocol
        (4, 5),  # protocol -> destination_port
        (5, 3),  # destination_port -> destination_ip
    ]

    counter_key = 6  # bytes_transferred

    results = data_processor.parse(path, links, counter_key, skip_header)

    elapsed = time.perf_counter() - start

    node_names = set()
    for pair in results:
        for node_name in pair:
            node_names.add(node_name)

    node_names = sorted(node_names)

    indexes = {}
    for index, name in enumerate(node_names):
        indexes[name] = index


    # print(node_names)
    #
    # print("\n\n")
    #
    # print(indexes)
    #
    # print("\n\n")
    #
    # print(list(results.values()))


    src = []
    targ = []
    for f, t in results:
        src.append(indexes[f])
        targ.append(indexes[t])



    fig = go.Figure(go.Sankey(
        node=dict(
            label=node_names,
            pad=8,
            thickness=15
        ),
        link=dict(
            source=src,
            target=targ,
            value=list(results.values())
        ),
    ))

    fig.update_layout(title_text=f"Network flow. File: {path}. Parsing took {elapsed:.3f} s", font_size=10)
    fig.show()


if __name__ == "__main__":
    main()
