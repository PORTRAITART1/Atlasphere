# FuncSea backend resources

FuncSea MCP owns resource initialization and resource operations. The template and App code do not create resources.

## Required sequence

1. Call `funcsea:status` alone before template assembly. If denied or unavailable, stop setup and report the reason.
2. Assemble the template as described in `SKILL.md`. If the state was not `READY`, call `funcsea:initialize`, then call `status` again.
3. Only after `READY`, use the database or object-storage tools.

The framework supplies `user_id`, `app_id`, `env`, and `workspace_ref` with each MCP call. Do not add these fields to tool parameters.

## Tools

- `status()`: returns the initialization state and missing resource names.
- `initialize()`: idempotently creates or gets database, OIDC, and OSS resources, then writes the complete configuration to APP KVS.
- `create_tables(schemas)`: accepts a list of flat JSON Schemas, applies table changes, and generates ORM models, services, routers, and an Alembic migration under `app/backend`.
  The MCP also ensures the trusted auth tables `users` and `oidc_states` exist; do not include or modify those tables in the request.
  Automatic updates are additive only: create a new table or add a nullable column. Do not change the type/nullability of an existing column or remove columns; use a new table or a reviewed manual migration for those changes.
- `get_table_names()`: returns sorted names of all current database tables, including protected system tables such as `users` and `oidc_states`. Use it to determine whether a target business table already exists; do not modify the protected tables.
- `get_schemas(table_names)`: reflects current database tables as JSON Schemas.
- `insert_table_data(table_name, rows)`: inserts or updates rows after reflecting the live table. A row with an existing primary-key `id` updates that row. A row without `id` is treated as new and never matches on `slug`, `name`, or other fields. Always omit `user_id`, `created_at`, and `updated_at`.
- `create_bucket(bucket_name, public=true)`: creates an OSS bucket.
- `upload_objects(bucket_name, object_paths)`: uploads files from the current workspace. Each path must be absolute and point to a regular file inside the workspace.
- `list_objects(bucket_name, max_list_items=100)`: lists object keys in a bucket.

Use plural table names and an integer `id`. For authenticated per-user data, set `create_only: true` in the first `create_tables` call for that table; the MCP adds and manages `user_id`. Do not try to retrofit ownership after creating the table. Treat generated models and migrations as MCP-owned output. The workspace Alembic head must match the live database revision; do not delete, reset, or hand-add migration roots between calls.

For an unbounded PostgreSQL text field, use `{"type":"string","format":"text"}`. Keep this format when reading or updating the schema; do not replace it with a length-limited string.

For fixed seed rows without `id`, do not repeat a successful `insert_table_data` call. `slug`, `name`, and other natural keys are not implicit upsert keys. Mark a stable natural key with `unique: true` in the original schema when duplicates must be rejected.

Example `create_tables` input:

```json
{
  "schemas": [
    {
      "title": "events",
      "type": "object",
      "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"}
      },
      "required": ["id", "name"],
      "create_only": false
    }
  ]
}
```

Do not wrap a schema as `{ "table_name": ..., "json_schema": ... }`.

## Configuration flow

`initialize` uses the FuncSea SDK once and reports the complete resource configuration through S2S to APP KVS. Every later database or OSS call reads the current APP KVS configuration; it does not request new resources from the SDK. MCP responses contain status and operation results, never database URLs, OIDC secrets, OSS tokens, or platform keys.

When the App starts through the normal Preview flow, `start_app_v2.sh` uses the existing S2S flow to load APP KVS into the App process environment. Do not copy runtime configuration into the template or a workspace `.env` file.
