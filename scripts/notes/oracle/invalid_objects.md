---
title: Find invalid objects in Oracle and recompile them
nav: Invalid objects
description: List invalid Oracle objects outside Oracle-maintained schemas, grouped by owner and type, find why they are invalid in DBA_ERRORS and recompile them with UTL_RECOMP.
---
## What it measures

The number of objects with `STATUS = 'INVALID'` in `DBA_OBJECTS`, grouped by owner and object type, for schemas where `DBA_USERS.ORACLE_MAINTAINED = 'N'`. Schemas created by Oracle (`SYS`, `SYSTEM`, `XDB`, `MDSYS` and the rest) are left out.

An object becomes invalid when something it depends on changes: a table altered, a package specification recompiled, a grant revoked, a database link dropped. Oracle recompiles an invalid object automatically the next time it is used; if that recompilation fails, the call fails with an error such as `ORA-04063` or `ORA-06508` in the application.

## How to read the result

- One row per owner and type, with `invalid_count`.
- Invalid objects right after a deployment are expected; what matters is whether they compile.
- `PACKAGE BODY` and `VIEW` objects that stay invalid usually have a real error: a missing column, a missing grant, a dropped object.

## Caveats and false positives

- Many invalid objects are harmless: they compile on first use. A count that drops to zero after `UTL_RECOMP` was a dependency cascade, not broken code.
- Objects owned by `PUBLIC` (public synonyms) are not counted, because `PUBLIC` is not a row of `DBA_USERS`.
- Some applications keep objects that never compile (code for a feature not licensed, links to systems that no longer exist). Check with the application owner before treating them as errors.
- The `ORACLE_MAINTAINED` column exists from Oracle 12.1.

## What to do next

1. List the objects and the compile errors:

    ```sql
    SELECT owner, object_type, object_name, last_ddl_time
      FROM dba_objects
     WHERE status = 'INVALID' AND owner = 'APP'
     ORDER BY object_type, object_name;

    SELECT owner, name, type, line, position, text
      FROM dba_errors
     WHERE owner = 'APP'
     ORDER BY name, type, sequence;
    ```

2. Recompile a schema in dependency order (needs a privileged user):

    ```sql
    EXEC UTL_RECOMP.RECOMP_SERIAL('APP');
    ```

    Or recompile one object: `ALTER PACKAGE app.billing COMPILE BODY;`
3. Run the check again. What stays invalid has an error in `DBA_ERRORS` to fix in the code or in the grants.
