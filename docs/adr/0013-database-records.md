# 0013 · Databases: connect read-only, index the schema, read rows when simulating

**Status:** accepted · **PRD:** 01 FR-1, FR-7; 04 §1–§6; 05 §2, §3, §6; 06 §4, §6, §7; 11 §4 · **Builds on** ADR 0001, 0003, 0005 and 0006 · **Used by** ADR 0012 §3a

## Context

A simulation is only convincing on the business's own records, and those are usually in a database. Connecting one has two risks. INCEPTIQ must never be able to change it. And an address an admin types could point at INCEPTIQ's own services, or at a cloud provider's metadata server.

## Decision

### 1. One plugin, four engines

- `iq_database` covers PostgreSQL, MySQL (and MariaDB), SQLite and BigQuery. The engine is a field in one form, and a project has one database connection.
- **Plugins reach a database only through `inceptiq_sdk.sql`,** as they reach the web only through `inceptiq_sdk.http`. It uses SQLAlchemy Core to read the schema and quote names. Engine names stay in the plugin.
- **BigQuery** uses the deployment's own Google identity, one dataset, and at most 100 MB billed per query. A service-account key is never accepted.

### 2. Connecting with credentials

- **Saving is the test.** The form is checked, the address is checked (§4), the plugin connects and checks the role (§3), and only then is anything stored. Each refusal has fixed words and never quotes the server.
- **The password** is a secret field on the connection, absent from every response and read by one function. It isn't encrypted by the app, so the database's own encryption protects it.
- **Editing:** a blank password keeps the old one only while the host and port are the same, so a stored password can't be sent to a new host.

### 3. Read-only, twice

**The role is checked** at connect and at every health check, and **one that can write is refused:**
- **PostgreSQL:** superuser and similar rights, a write grant on any table or column, or membership of a role that has one.
- **MySQL:** anything beyond `USAGE`, `SELECT`, `SHOW VIEW` and `SHOW DATABASES`. It is an allow-list, so a privilege we don't know is refused too.
- **BigQuery** has no read-only session, so the operator grants view access only.

The form shows a script that makes a read-only role.

**The session is read-only as well:** a read-only transaction, 5-second limits, and no local file loading on MySQL.

**Statements are built by code** from a validated query, against the live schema. Every value is a parameter and every read has a limit. No caller passes SQL text, and **no model ever writes it.**

### 4. Any host, safely

`core/integrations/netguard.py` checks every address a name resolves to, then the plugin connects to exactly the address that was checked, so a name can't change in between. TLS still verifies the name.
- **Always refused:** loopback, link-local (the metadata server), multicast and reserved addresses in every form, and INCEPTIQ's own services.
- **Private addresses are refused** unless `IQ_DB_ALLOWED_NETWORKS` lists them. A bad list stops the boot.
- **TLS:** `verify` by default; `require` is encrypted but shows a warning; `off` only inside an allowed network. There is no "prefer", which would downgrade silently.

### 5. SQLite is an upload

At most 20 MB, checked before it is stored, and opened in memory. No path from a client is ever opened.

### 6. The schema index

- The scope step lists tables and views (at most 2,000), and a scope holds at most 200.
- Each table is one `node` with its columns, keys, comments, a row estimate and at most 5 sample rows.
- **A short code list per column:** a text column's distinct values, when there are at most 20 of them. They let a filter use a real value (`status = 'on_account'`).
- The schema is read when the scope is saved, on "Sync now" and on reconnect. Rows are read fresh at simulation, and one that names a column since removed fails with a reason.

### 7. Personal data

- **Columns are marked as personal** by name (contact details, IDs, birth dates, special categories, names) and through foreign keys. An admin can change any mark. Primary keys aren't marked by themselves, so record IDs stay readable.
- **A mark keeps a column's values from the model.** It doesn't hide rows from people.
- **Rows aren't masked.** The business chooses the database and the user. One that wants personal data out connects a masked copy.

| Data | Sent to a model | Stored |
|---|---|---|
| Table and column names, types, keys, comments | Yes, at most 40 tables | On the table's node |
| Code lists of unmarked columns | Yes | On the table's node |
| Sample rows | **Never** | On the table's node, for admins only |
| Rows read for a simulation | **Never:** the sandbox runs on them | With the simulation, as its evidence |
| Host, user, password, file | **Never** | On the connection |

No log holds a host, a user, a table or column name, a value or SQL.

### 8. Reading rows for a simulation

`Connection.read_rows(query)` takes a table, up to 50 columns, up to 3 joins along known foreign keys, up to 10 filters and at most 200 rows, ordered by primary key so a read repeats. It is a method, not an agent tool. `core/integrations/table_read.py` checks the query against the schema and the scope first. Decimals come back as exact text, never as floats.

### 9. The screens

The connect form (engine, address, TLS, or a file), a table picker with each column's type, key and personal-data switch, and a status per table. People who aren't admins see table names and status only.

### 10. Storage

`connection.secrets`; `connection.details` for what admins may see; and `db_file` for an upload, kept apart so it never rides along with a connection. All go with the connection.

### 11. No engine name in core

Core sees a category, `db_credentials` and the SDK's query types. A test checks that no engine or driver is named outside the plugin and the web's catalogue.

### 12. Test databases

The `dbs` Compose profile starts a MySQL server and `demo-erpdb`, a MariaDB with ERPNext-shaped tables made by `synthetic/erp_db.py`. Its recorded schema is also the fixture for PROTOLAB's mapping cases.

## Rejected

| Option | Why not |
|---|---|
| MCP Toolbox for Databases | Its queries are written in advance for each customer, so it can't follow a new request |
| A plugin per engine | Three connect flows for one form |
| SQL written by a model, even checked | It breaks a rule we don't bend |
| A warning for a role that can write | A stored credential that can write is a bigger loss if it leaks |
| Rows through an agent tool | They could reach a model |
| Columns as graph nodes | Nothing walks them |

## Consequences

- In the cloud, a customer's firewall needs INCEPTIQ's outgoing address.
- One database per project, with no connection pool.
