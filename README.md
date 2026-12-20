# Canonical Data — Ethereum Historical Data

Historical Ethereum mainnet ERC-20 transfers and normalized Uniswap V2/V3 trades, delivered as Apache Parquet.

[Website](https://canonicaldata.org) · [Full dataset](https://canonicaldata.org/datasets/ethereum) · [Request access](https://canonicaldata.org/apply) · [Contact](mailto:contact@canonicaldata.org)

## Download the small public sample

**[Download both tables as a ZIP — 15.4 MB](https://github.com/Jelu10/ethereum-historical-data/releases/download/sample-v2.0.0/ethereum_sample_v2.zip)**

No registration or API key is required. Unzip the archive before running the examples.

| File | Rows | Download size |
| --- | ---: | ---: |
| [DEX trades](https://github.com/Jelu10/ethereum-historical-data/releases/download/sample-v2.0.0/dex_trades_sample.parquet) | 22,842 | 0.66 MB |
| [ERC-20 transfers](https://github.com/Jelu10/ethereum-historical-data/releases/download/sample-v2.0.0/erc20_transfers_sample.parquet) | 542,652 | 14.73 MB |

Both tables cover **26,611,000 ≤ block_number < 26,612,000**: 1,000 consecutive block headers on 12 December 2026 UTC. They use ZSTD compression and preserve the current production event schemas, including `block_timestamp_unix` in UTC seconds. Sizes use decimal MB.

[Release details](https://github.com/Jelu10/ethereum-historical-data/releases/tag/sample-v2.0.0) · [Manifest](https://github.com/Jelu10/ethereum-historical-data/releases/download/sample-v2.0.0/manifest.json) · [SHA-256 checksums](https://github.com/Jelu10/ethereum-historical-data/releases/download/sample-v2.0.0/SHA256SUMS)

To verify downloaded release assets, put them and `SHA256SUMS` in the same directory:

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

The ZIP contains both Parquet tables, the manifest and a short README. The external checksum file verifies the ZIP and individual release assets. A versioned copy of the manifest is in [`samples/sample-v2.0.0/manifest.json`](samples/sample-v2.0.0/manifest.json).

## Full dataset snapshot

The completed source export used for this sample ends at block **26,621,454** and contains:

| Component | Rows |
| --- | ---: |
| ERC-20 transfers | 3,978,674,742 |
| Uniswap V2/V3 trades | 466,259,810 |

The full export is partitioned by UTC date and additionally contains blocks, pool metadata and token metadata. Those additional tables are **not** included in this small sample. Dataset counts are from the completed export manifest; they do not establish correctness of every individual decoded event.

## Schemas and exact binary encoding

- [DEX trades](schemas/dex_trades.md)
- [ERC-20 transfers](schemas/erc20_transfers.md)

Addresses remain raw 20-byte binary values. Amounts remain exact unsigned 256-bit integers encoded as big-endian binary, not floating-point numbers. Token amounts require token decimals to normalize; metadata is not bundled in this sample.

Protocol identifiers: `0` = Uniswap V2, `1` = Uniswap V3.

## Quick start

From the directory containing the unzipped files, run these DuckDB queries:

```sql
DESCRIBE SELECT * FROM read_parquet('dex_trades_sample.parquet');

SELECT block_number, log_index, protocol,
       '0x' || lower(hex(pool)) AS pool,
       block_timestamp_unix
FROM read_parquet('dex_trades_sample.parquet')
ORDER BY block_number, log_index
LIMIT 10;

SELECT count(*) AS transfers
FROM read_parquet('erc20_transfers_sample.parquet');
```

Python with PyArrow (install `pyarrow` first):

```python
import pyarrow.parquet as pq

table = pq.read_table('erc20_transfers_sample.parquet')
print(table.schema)
row = table.slice(0, 1).to_pylist()[0]
print('0x' + row['token'].hex())
print(int.from_bytes(row['amount'], 'big'))  # exact raw integer
```

More examples: [`examples/duckdb_queries.sql`](examples/duckdb_queries.sql).

## Sample generation and validation

[`scripts/export_sample.py`](scripts/export_sample.py) reads a completed production export without modifying it and writes a separate bounded sample. Example with PyArrow installed:

```sh
python scripts/export_sample.py \
  --source /path/to/completed-export \
  --output /path/to/new-sample-directory \
  --date 2026-12-12 --start 26611000 --end 26612000
```

Validation confirmed all 1,000 requested block headers exist, retained every event row in the interval with its source schema, checked unique `(block_number, log_index)` keys and non-null fields, and compared the written Parquet against the selected source rows exactly. SHA-256 checksums identify published files. This validates extraction fidelity, not a fresh comparison of events against Ethereum RPC.

## Limitations and use

- This is a contiguous historical interval for evaluating schema and tooling, not a statistically representative sample of all Ethereum history or a live data feed.
- DEX coverage is limited to normalized Uniswap V2/V3 swaps; unsupported or unrepresentable swaps are excluded by the ingestion pipeline.
- Token decimals, symbols, names, transaction hashes and USD valuations are not bundled in these two sample tables.
- Public download availability does not grant a separate open-source or redistribution license. Contact **contact@canonicaldata.org** to confirm terms for commercial use or redistribution.
- The older `sample-v1.0` release remains available for reproducibility; it is larger and lacks event timestamps. Use `sample-v2.0.0` for the current production schema.

Full historical access is reviewed manually through [canonicaldata.org/apply](https://canonicaldata.org/apply).
