"""Read a completed export and write a bounded, validated public sample elsewhere.

Requires PyArrow. The source dataset is opened for reading only.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--date', required=True, help='UTC partition date containing the full interval')
    parser.add_argument('--start', required=True, type=int)
    parser.add_argument('--end', required=True, type=int, help='Exclusive block boundary')
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if source == output or source in output.parents or output in source.parents:
        raise ValueError('Output must be separate from source')
    if not 0 < args.end - args.start <= 1000:
        raise ValueError('Sample must cover 1–1000 blocks')
    manifest = json.loads((source / '_manifest.json').read_text())
    if manifest['status'] != 'complete' or not (source / '_SUCCESS').is_file():
        raise ValueError('Source export is not complete')
    blocks = ds.dataset(sorted((source / 'blocks' / ('date=' + args.date)).glob('*.parquet')), format='parquet')
    headers = blocks.to_table(filter=(ds.field('number') >= args.start) & (ds.field('number') < args.end), use_threads=False)
    if sorted(headers['number'].to_pylist()) != list(range(args.start, args.end)):
        raise ValueError('Block headers do not cover the entire requested interval')
    output.mkdir(parents=True, exist_ok=False)
    report = {
        'version': 'sample-v2.0.0', 'network': 'ethereum-mainnet',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'first_block': args.start, 'end_block_exclusive': args.end,
        'block_count': args.end - args.start, 'source_snapshot_last_block': manifest['source_tip'],
        'compression': 'ZSTD', 'files': [],
        'limitations': 'Contiguous historical interval, not a statistically representative sample. No token metadata included. Amounts retain exact raw binary uint256 values.',
    }
    for table in ('dex_trades', 'erc20_transfers'):
        paths = sorted((source / table / ('date=' + args.date)).glob('*.parquet'))
        dataset = ds.dataset(paths, format='parquet')
        data = dataset.to_table(filter=(ds.field('block_number') >= args.start) & (ds.field('block_number') < args.end), use_threads=False)
        data = data.sort_by([('block_number', 'ascending'), ('log_index', 'ascending')])
        if not data.num_rows or data.schema != dataset.schema or any(c.null_count for c in data.columns):
            raise ValueError('Empty sample, changed schema or unexpected nulls')
        keys = list(zip(data['block_number'].to_pylist(), data['log_index'].to_pylist()))
        if len(keys) != len(set(keys)):
            raise ValueError('Duplicate event keys')
        path = output / (table + '_sample.parquet')
        pq.write_table(data, path, compression='zstd', compression_level=3, row_group_size=50000)
        restored = pq.ParquetFile(path).read()
        if not restored.equals(data, check_metadata=True):
            raise ValueError('Parquet round trip differs from source')
        report['files'].append({
            'name': path.name, 'rows': data.num_rows, 'bytes': path.stat().st_size,
            'sha256': sha256(path), 'first_event_block': min(data['block_number'].to_pylist()),
            'last_event_block': max(data['block_number'].to_pylist()),
            'first_timestamp_unix': pc.min(data['block_timestamp_unix']).as_py(),
            'last_timestamp_unix': pc.max(data['block_timestamp_unix']).as_py(),
            'schema': [{'name': f.name, 'type': str(f.type), 'nullable': f.nullable} for f in data.schema],
            'validation': 'All selected source rows preserved; exact round trip, no nulls, unique (block_number, log_index), sorted.',
        })
    (output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    (output / 'README.txt').write_text(
        'Canonical Data Ethereum sample v2.0.0\n'
        f'Blocks {args.start:,} through {args.end-1:,} inclusive.\n'
        'Documentation and queries: https://github.com/Jelu10/ethereum-historical-data\n'
        'Website and full-dataset access: https://canonicaldata.org\n'
        'Addresses: raw 20-byte binary; amounts: raw uint256, big-endian.\n'
        'block_timestamp_unix: UTC seconds. Token metadata is not included.\n'
        'This sample does not establish full-dataset completeness or representativeness.\n'
        'Contact contact@canonicaldata.org for commercial use or redistribution terms.\n'
    )
    files = sorted(output.iterdir())
    with zipfile.ZipFile(output / 'ethereum_sample_v2.zip', 'x', compression=zipfile.ZIP_STORED) as archive:
        for path in files:
            archive.write(path, path.name)
    (output / 'SHA256SUMS').write_text(''.join(f'{sha256(p)}  {p.name}\n' for p in sorted(output.iterdir())))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
