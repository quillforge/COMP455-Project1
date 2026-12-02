import csv
import sys
from pathlib import Path

import plotly.graph_objects as go
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SRC_DIR.parent

for path in (str(SRC_DIR), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

import data_processor  # noqa: E402

from main import (  # noqa: E402
    build_sankey_data,
    create_sankey_figure,
    parse_flow_data,
)

COUNTER_KEY = 6
COLUMNS_IN_FILE = 7
SKIP_HEADER = "flow_id"
LINKS = [(2, 4), (4, 5), (5, 3)]
FILTERS = []

HEADER = [
    "flow_id",
    "timestamp",
    "source_ip",
    "destination_ip",
    "protocol",
    "destination_port",
    "bytes_transferred",
]


def write_flows_csv(path: Path, rows: list[list[str]], include_header: bool = True) -> str:
    """Helper to write synthetic network flow CSV fixtures."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if include_header:
            writer.writerow(HEADER)
        writer.writerows(rows)
    return str(path)


# ---------------------------------------------------------------------------
# 1. Missing Entries & Malformed Rows
# ---------------------------------------------------------------------------


def test_missing_source_destination_port_protocol(tmp_path: Path):
    """Verify rows with missing/blank source, destination, port, or protocol fail safely."""
    rows = [
        # Baseline valid flow: 100 bytes
        ["1", "1700000001", "10.0.0.1", "10.0.0.2", "TCP", "443", "100"],
        # Missing source_ip (col 2) -> skips (2, 4); keeps (4, 5) and (5, 3)
        ["2", "1700000002", "", "10.0.0.2", "TCP", "80", "200"],
        # Missing destination_ip (col 3) -> skips (5, 3); keeps (2, 4) and (4, 5)
        ["3", "1700000003", "10.0.0.3", "   ", "UDP", "53", "300"],
        # Missing protocol (col 4) -> skips (2, 4) and (4, 5); keeps (5, 3)
        ["4", "1700000004", "10.0.0.4", "10.0.0.5", "", "8080", "400"],
        # Missing destination_port (col 5) -> skips (4, 5) and (5, 3); keeps (2, 4)
        ["5", "1700000005", "10.0.0.6", "10.0.0.7", "ICMP", "", "500"],
    ]
    csv_path = write_flows_csv(tmp_path / "missing_fields.csv", rows)

    results = data_processor.parse(
        csv_path, LINKS, COLUMNS_IN_FILE, COUNTER_KEY, SKIP_HEADER, FILTERS, chunks=1
    )

    assert results[("10.0.0.1", "TCP")] == 100.0
    assert results[("10.0.0.3", "UDP")] == 300.0
    assert results[("10.0.0.6", "ICMP")] == 500.0

    assert results[("TCP", "443")] == 100.0
    assert results[("TCP", "80")] == 200.0
    assert results[("UDP", "53")] == 300.0

    assert results[("443", "10.0.0.2")] == 100.0
    assert results[("80", "10.0.0.2")] == 200.0
    assert results[("8080", "10.0.0.5")] == 400.0

    # Links involving blank endpoints must not be created
    assert not any(src == "" or dst == "" for src, dst in results)


def test_malformed_rows_and_invalid_counters(tmp_path: Path):
    """Short rows, non-numeric byte counters, and header rows should be skipped cleanly."""
    rows = [
        ["1", "1700000001", "10.0.0.1", "10.0.0.2", "TCP", "443", "250"],
        ["2", "1700000002", "10.0.0.1", "10.0.0.2", "TCP"],  # too few columns (< 7)
        ["3", "1700000003", "10.0.0.1", "10.0.0.2", "TCP", "443", "not_a_number"],
        ["4", "1700000004", "10.0.0.1", "10.0.0.2", "TCP", "443", ""],
    ]
    csv_path = write_flows_csv(tmp_path / "malformed.csv", rows)

    results = data_processor.parse(
        csv_path, LINKS, COLUMNS_IN_FILE, COUNTER_KEY, SKIP_HEADER, FILTERS, chunks=1
    )

    assert results == {
        ("10.0.0.1", "TCP"): 250.0,
        ("TCP", "443"): 250.0,
        ("443", "10.0.0.2"): 250.0,
    }


def test_empty_and_header_only_files(tmp_path: Path):
    """Empty or header-only CSVs should return empty results and empty Sankey arrays."""
    header_only_path = write_flows_csv(tmp_path / "header_only.csv", rows=[], include_header=True)
    results, elapsed = parse_flow_data(header_only_path)

    assert results == {}
    assert elapsed >= 0.0

    labels, src, targ, values = build_sankey_data(results)
    assert labels == []
    assert src == []
    assert targ == []
    assert values == []

    fig = create_sankey_figure(header_only_path, results, elapsed)
    assert isinstance(fig, go.Figure)


# ---------------------------------------------------------------------------
# 2. Heavy Data Skew (Single Port, Destination, or Protocol)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "skew_field,skew_value",
    [
        ("port", "443"),
        ("destination", "198.51.100.10"),
        ("protocol", "TCP"),
    ],
)
def test_heavy_skew_single_target(tmp_path: Path, skew_field: str, skew_value: str):
    """Verify aggregation and Sankey index mapping when traffic heavily favors one value."""
    rows = []
    skew_count = 1500
    skew_bytes = 2048

    for i in range(skew_count):
        src_ip = f"10.1.{(i // 250) + 1}.{(i % 250) + 1}"
        dst_ip = skew_value if skew_field == "destination" else f"192.0.2.{i % 20 + 1}"
        proto = skew_value if skew_field == "protocol" else "TCP"
        port = skew_value if skew_field == "port" else str(10000 + (i % 50))
        rows.append([str(i), "1700000010", src_ip, dst_ip, proto, port, str(skew_bytes)])

    # Add a small set of non-skewed flows for contrast
    for j in range(10):
        rows.append([
            str(skew_count + j),
            "1700000011",
            "10.99.99.99",
            "198.51.100.254",
            "UDP",
            "53",
            "64",
        ])

    csv_path = write_flows_csv(tmp_path / f"skew_{skew_field}.csv", rows)
    results = data_processor.parse(
        csv_path, LINKS, COLUMNS_IN_FILE, COUNTER_KEY, SKIP_HEADER, FILTERS, chunks=2
    )

    if skew_field == "port":
        assert results[("TCP", "443")] == skew_count * skew_bytes
    elif skew_field == "destination":
        total_to_skew_dst = sum(
            val for (_, dst), val in results.items() if dst == skew_value
        )
        assert total_to_skew_dst == skew_count * skew_bytes
    elif skew_field == "protocol":
        total_to_skew_proto = sum(
            val for (_, dst), val in results.items() if dst == skew_value
        )
        assert total_to_skew_proto == skew_count * skew_bytes

    labels, src, targ, values = build_sankey_data(results)
    assert len(labels) == len(set(labels))
    assert len(src) == len(targ) == len(values) == len(results)
    assert all(0 <= idx < len(labels) for idx in src + targ)
    assert max(values) >= skew_bytes


# ---------------------------------------------------------------------------
# 3. Chunking Consistency & Performance / Slowdown Checks
# ---------------------------------------------------------------------------


def test_chunk_counts_produce_identical_totals(tmp_path: Path):
    """Ensure parallel chunk boundaries do not drop or double-count rows."""
    rows = [
        [
            str(i),
            str(1700000000 + i),
            f"10.0.{i % 16}.{i % 254 + 1}",
            f"172.16.0.{i % 8 + 1}",
            "TCP" if i % 2 == 0 else "UDP",
            str(443 if i % 3 == 0 else 8000 + (i % 20)),
            "128",
        ]
        for i in range(500)
    ]
    csv_path = write_flows_csv(tmp_path / "chunk_check.csv", rows)

    single_chunk = data_processor.parse(
        csv_path, LINKS, COLUMNS_IN_FILE, COUNTER_KEY, SKIP_HEADER, FILTERS, chunks=1
    )
    multi_chunk = data_processor.parse(
        csv_path, LINKS, COLUMNS_IN_FILE, COUNTER_KEY, SKIP_HEADER, FILTERS, chunks=7
    )

    assert single_chunk == multi_chunk


def test_large_dataset_runtime_and_skew_slowdown(tmp_path: Path):
    """Catch performance regressions when parsing larger logs or heavy cardinality/skew."""
    num_rows = 100_000
    rows = [
        [
            str(i),
            str(1700000000 + (i % 3600)),
            f"10.{(i // 65536) % 256}.{(i // 256) % 256}.{i % 256}",
            "10.255.255.1" if i % 10 != 0 else f"10.255.{(i // 256) % 256}.{i % 256}",
            "TCP" if i % 5 != 0 else "UDP",
            "443" if i % 8 != 0 else str(1024 + (i % 500)),
            "1024",
        ]
        for i in range(num_rows)
    ]
    csv_path = write_flows_csv(tmp_path / "large_skewed.csv", rows)

    results, elapsed = parse_flow_data(csv_path, links=LINKS, filters=FILTERS)

    assert results[("443", "10.255.255.1")] > 0
    # Adjust this ceiling if running on very low-power CI containers
    assert elapsed < 5.0, f"Parsing {num_rows} rows took {elapsed:.2f}s (possible slowdown)"
