# ERC-20 Transfers Schema

ERC-20 `Transfer` events extracted from Ethereum logs.

| Column         | Type     | Description                                                                                             |
| -------------- | -------- | ------------------------------------------------------------------------------------------------------- |
| `block_number` | `BIGINT` | Ethereum block number containing the transfer.                                                          |
| `log_index`    | `BIGINT` | Log index within the block. Together with `block_number`, this uniquely identifies the originating log. |
| `token`        | `BLOB`   | 20-byte address of the ERC-20 token contract.                                                           |
| `sender`       | `BLOB`   | 20-byte address of the sender.                                                                          |
| `recipient`    | `BLOB`   | 20-byte address of the recipient.                                                                       |
| `amount`       | `BLOB`   | Raw unsigned ERC-20 token amount before decimal normalization.                                          |
| `block_timestamp_unix` | `BIGINT` | Block timestamp in UTC seconds since the Unix epoch. Included in sample-v2.0.0 and the current production export. |

Parquet physical types are `int64` for the integer fields and `binary` for the BLOB fields. All fields in sample-v2.0.0 are non-nullable. The older sample-v1.0 omits the timestamp column.

## Binary encoding

Ethereum addresses are stored as raw 20-byte binary values rather than hexadecimal strings.

`amount` is stored as a raw unsigned 256-bit integer. The byte order is big-endian.

Token amounts can be converted to human-readable form using the token's `decimals` metadata:

```text
human_amount = raw_amount / 10^decimals
```

## Ordering

Rows are ordered by:

```text
(block_number, log_index)
```
