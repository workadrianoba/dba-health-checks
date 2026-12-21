---
title: Find duplicate indexes in PostgreSQL
nav: Duplicate indexes
description: Find PostgreSQL indexes defined twice on the same table and columns with a pg_index query, what the query compares and what it does not, and how to drop the extra one safely.
---
## What it measures

Groups of indexes in the current database that have the same table, the same column list (`indkey`), the same operator classes (`indclass`), the same expressions and the same partial-index predicate, read from `pg_index`. Each group is one row with the indexes involved and their combined size.

Duplicates usually come from migrations that add an index that already exists under another name, or from an ORM creating one next to a hand-made one. Every duplicate doubles the write cost for that index and the space it takes, for no benefit.

## How to read the result

- `indexes` lists the indexes of the group in OID order, so the first one is normally the oldest.
- `total_size` is the size of all indexes in the group together; dropping all but one gives back roughly `total_size` divided by the number of indexes.

## Caveats and false positives

The query does not compare everything that defines an index. Check the definitions before dropping:

- Uniqueness is not compared. A unique index and a non-unique one on the same columns are grouped together. Keep the unique one. `DROP INDEX` on an index that backs a primary key or unique constraint fails; removing it means dropping the constraint.
- Column options are not compared: sort order (`DESC`, `NULLS FIRST`) and collation. Two indexes on the same text column with different collations are different indexes for queries that use a specific collation.
- The access method is not compared directly, but operator classes belong to one access method, so a B-tree and a GIN index on the same column are not grouped.

Indexes whose columns only partly overlap (for example `(a)` and `(a, b)`) are not reported. The first is often redundant, but that depends on the queries and on uniqueness, so this check leaves it out.

## What to do next

1. Compare the full definitions:

    ```sql
    SELECT indexrelid::regclass, pg_get_indexdef(indexrelid), indisunique, indisprimary
      FROM pg_index
     WHERE indrelid = 'public.orders'::regclass;
    ```

2. Check whether any of them backs a constraint: `SELECT conname FROM pg_constraint WHERE conindid = 'public.orders_customer_idx'::regclass;`
3. Drop the extra one without blocking writes:

    ```sql
    DROP INDEX CONCURRENTLY public.orders_customer_idx2;
    ```
