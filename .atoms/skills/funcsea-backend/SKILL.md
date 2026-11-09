---
name: funcsea-backend
description: Initialize a FuncSea template and use MCP resources for full-stack App development.
alwaysApply: false
roles:
  - Alex
  - Alex Subagent
---

# FuncSea backend

The Skill assembles the App template from the read-only `mgx_template` source; `funcsea:*` MCP tools own resources and APP KVS.

## Workflow

1. Read `references/backend-resources.md`, then call `funcsea:status` alone before changing template files.
   The framework checks eligibility for a new project. If denied or the service is unavailable, stop FuncSea setup
   and report the reason; do not assemble the template or claim backend readiness.

2. From the project root, initialize the template once.
   - Empty workspace: use `full`.
   - Existing supported `app/frontend`: use `backend-only`.
   - The framework normally provides `FUNCTIONS_SEA_TEMPLATES_DIR`, pointing to the `mgx_template/templates/function_sea` directory. If it is absent, the script uses `TEMPLATES_DIR/function_sea`, `TEMPLATE_ROOT/function_sea`, or `/app/templates/function_sea` and only reads that directory.

   ```bash
   python .atoms/skills/funcsea-backend/scripts/init_template.py \
     --workspace "$PWD" \
     --mode full
   ```

   The script resolves `templates/general/manifest.json`, expands module dependencies, and publishes the result atomically. `full` assembles the complete template and module injections; `backend-only` adds the backend, missing frontend support files, and the required SDK dependency without rewriting existing pages or routes. It does not call `ProjectBuilder`, `manager.py`, FuncSea SDK, S2S, or MCP.

3. Read `app/backend/README.md`; read the other references when the corresponding feature is needed:
   - `references/backend-resources.md`: MCP initialization, database, and storage tools.
   - `references/web_sdk.md`: frontend SDK.
   - `references/custom_api.md`: backend APIs and payments.
   - `references/ai_capability.md`: AI.
   - `references/object_storage.md`: storage.

4. If status was not `READY`, call `funcsea:initialize` after template assembly, then recheck status before database or OSS work.

5. Database: `create_tables`, `get_table_names`, `get_schemas`, `insert_table_data`. Pass flat schema items directly,
   for example `schemas=[{"title":"events","type":"object","properties":{...}}]`; never use
   `table_name`/`json_schema` wrappers. Use plural table names and an integer `id`; set
   `create_only: true` only for authenticated per-user data, and omit managed fields when inserting.
   `create_tables` supports new tables and nullable-column additions only; do not evolve existing
   column types/nullability or remove columns. Storage: `create_bucket`, `upload_objects`, `list_objects`.

6. Keep the tool working directory aligned with the task: project root for template/MCP setup,
   app/backend for Python checks, and app/frontend for frontend edits and builds.

7. The template assembly installs the SDK-backed authentication adapter when missing (`backend-only` preserves existing auth files).
   Do not rewrite template-managed `src/pages/AuthCallback.tsx`, `src/contexts/AuthContext.tsx`, or `src/lib/auth.ts`.
   Business code must use `client.auth.*`
   and `client.apiCall.invoke` rather than calling `/api/v1/auth/*` directly.
   After `backend-only`, preserve existing custom auth contracts and adapt newly added helpers to them when needed.
   If dependencies were added, use the project's package manager to install them and update its lockfile before building.
   Keep business UI and routes intact, wire the matching provider for `useAuth`, and ensure `/auth/callback` has one route
   to `AuthCallback`. Do not inject template demo pages or headers.

8. Before Preview, run `cd app/frontend && pnpm exec tsc -p tsconfig.app.json --noEmit && pnpm run build`.
   For a full-stack FuncSea App, call
   `Previewer.preview_project(project_path="<absolute-workspace>/app")`; do not provide custom install
   or dev commands. If Preview reports a backend Router import failure, fix that Router before UI
   testing. Only call CheckUI after Preview succeeds.

## Boundaries

- The template assembly script reads the configured template directory, or the `TEMPLATES_DIR/function_sea`, `TEMPLATE_ROOT/function_sea`, and `/app/templates/function_sea` defaults; it has no credentials and does not call SDK, S2S, or MCP.
- Local tests can set `FUNCTIONS_SEA_TEMPLATES_DIR` to a local `mgx_template/templates/function_sea` directory before running the script.
- The generated project does not include the source `skills_docs` directory; read the deployed Skill references instead.
- MCP never returns credentials; startup loads APP KVS through S2S.
- The framework injects `user_id`, `app_id`, `env`, and `workspace_ref`.
- Do not modify `app/backend/core/**`, `main.py`, `lambda_handler.py`, generated models, or migrations.
