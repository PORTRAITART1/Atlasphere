---
name: gateway-email
description: Read when the app needs to send transactional or notification email through the Atoms gateway, or when you need to create an email template or send/check an email while building.
alwaysApply: false
roles:
  - Alex
---

# Email (gateway)

Email is provided by the Atoms gateway as MCP tools. Call `FrontendEngineer.select_capabilities` first: it issues the keys and makes these tools available. Two callers use the same gateway and do different jobs:

| Caller | When | What it does | How |
|---|---|---|---|
| You (the agent) | While building | Create/check email templates; send a real test only when the user asks | `RoleZero.mcp_call_tool` (tool names use `:`, e.g. `email:list_templates`) |
| The generated app | At runtime, in backend Python | Only send emails (and optionally check status) | MCP client with gateway keys from env vars (tool names use `.`, e.g. `email.send`) |

Templates are a build-time artifact: you create them, the app only references their `template_id`. Never put a key in source code, docs, logs or commits, and never call the gateway from frontend code. Use only tools returned by `RoleZero.mcp_list_tools`; do not invent others.

## Part A: what you do as the agent (build time)

### Tools

Templates:
- `email:list_templates`: no arguments; the templates are in `items`. It also returns built-in platform templates (`is_builtin: true`, e.g. `confirm_signup`); those are for the platform's own flows, create your own instead of reusing them.
- `email:create_template`: required `template_id`, `fields`; also `subject`, `body`, `body_type` (`html`/`text`, default `html`), `name`, `description`. `fields` declares the template variables (`{}` if none), e.g. `{"name": {"type": "string", "required": true}}`; `subject`/`body` reference them with single braces, e.g. `Hi {name}`.
- `email:get_template`, `email:update_template`, `email:delete_template`: by `template_id`.
- Not needed for generated apps: `ai_generate` / `ai_edit` (AI drafting, unavailable when the platform has no AI configured), the draft and version tools (`save_draft`, `accept_draft`, `discard_draft`, `create_version`, `publish_version`), `init_templates` (adds the built-in platform templates), `test_send` (use `email:send` for a real test), and `analytics` (aggregate counts). Create and update templates directly instead.

Call shape: `tool_name` is its own argument, and `parameters` holds only the tool's fields as one object (`fields` is an object, not a JSON string). For example, call `RoleZero.mcp_call_tool` with `tool_name` = `email:create_template` and `parameters` = `{"template_id": "signup_confirmation", "name": "Signup confirmation", "subject": "Welcome, {name}", "body": "<p>Hi {name}, your code is {code}.</p>", "fields": {"name": {"type": "string", "required": true}, "code": {"type": "string", "required": true}}}`.

Sender domain:
- `email:get_active_domain`: no arguments. Returns `{"domain": {...}}` for the app's one sender domain, or `{"domain": null}` when none is bound, active and ready. A domain can send only when `sending_ready` is true; the actual From address is `sender_email` (not `root_domain`). A ready domain does not guarantee delivery.

Sending and checking:
- `email:send`: required `to`, `idempotency_key` (non-blank, at most 128 characters; a call without it is rejected as `invalid_input`) and a `template_id` with its `variables` (a missing required variable fails with `VARIABLE_MISSING`); also `cc`, `bcc`, `reply_to`, `attachments`. It also accepts `subject` + `body` instead of a template, but generated apps always send from a template. At build time send only when the user asked for a real test, with a stable `idempotency_key`.
- `email:get_message` (by `message_id`) and `email:list_messages` (`days`, `page`, `page_size`, `template_id`, `status`; the messages are in `items`).

### Flow

0. Right after `select_capabilities` enables email, call `email:get_active_domain`. If there is no domain or `sending_ready` is not true, do not start any development. The sender domain is managed in the Mailbox (邮箱) section of the platform's Atoms Cloud panel, which appears only after the backend is activated: if `<Backend Status>` says the backend is NOT activated, call `FrontendEngineer.activate_backend` first. Then stop the request and tell the user to add and verify a sender domain there. When they say it is done, call `email:get_active_domain` again and continue only once a domain is ready; never take the user's word for it.
1. Decide which emails the app needs and the variables each uses; write the wording yourself unless the user asked to choose it (then ask once, as your prompt says for clarifications). `email:list_templates` and reuse a non-builtin template that already fits.
2. Otherwise `email:create_template` with a stable `template_id` (e.g. `signup_confirmation`), `subject`, `body`, and `fields` covering every variable used. Include every value the recipient needs to act on (code, link, order or ticket number, status). Put links as plain text in the body, not inside `href` or other attributes: the gateway URL-encodes attributes and the variable stops working.
3. `email:get_template` and check its `fields` match the variables your code will pass, then write the `template_id` and variable names into the app code as constants (not secrets).
4. Only if the user asked for a real test, `email:send` from the template to the user's own address, with every required variable and a stable `idempotency_key`; never to made-up addresses such as example.com.

### Rules

- Do not ask the user for email keys or a mail provider; the gateway is already set up.
- `status: queued` only means the message was accepted, not delivered. Do not tell the user it was delivered; use `email:get_message` to check.
- On `outcome_unknown` or a timeout, do NOT retry blindly; check `email:list_messages` / `email:get_message` first.
- `TEMPLATE_NOT_FOUND`: create the template instead of retrying. `TEMPLATE_ALREADY_EXISTS`: `email:get_template` to check `fields`, then reuse or `email:update_template`.
- If template creation is unavailable or rejected, tell the user plainly; do not fake success.
- When an app later reports sending failures, `email:get_active_domain` shows whether its sender domain is still ready (a domain can be disabled, expire its check, or report `provider_error`).
- To check what was sent, trust the gateway (`email:list_messages` / `email:get_message`). For overall sending statistics (sent, delivered, bounced), point the user to the Mailbox (邮箱) section of the Atoms Cloud panel; do not build them yourself. Describe only what that page has: the template list (expand a template to see its body) and Analytics & logs (分析和日志), which filters by time range, template and status only. It has no search and no per-message details, so to find one email, look it up yourself with `email:list_messages` / `email:get_message` and tell the user the result. Do not curl the preview app's routes to trigger sends: that sends real emails under the shared app identity, and the preview database differs from the published app's.

## Part B: what the generated app does (runtime)

The app only sends, from backend Python code (a service module called by the route that triggers the email). Read these env vars inside functions, not at import time:

- `FUNCSEAUGW_BASE_URL`: public Kong gateway base URL
- `FUNCSEAUGW_KONG_TOKEN`: app-specific signed JWT for Kong ingress; use it as-is, never sign tokens in the app
- `FUNCSEAUGW_RT_KEY`: runtime scene key
- `FUNCSEAUGW_EMAIL_CONNECTION_KEY`: connection key for email (every capability has its own `FUNCSEAUGW_<NAME>_CONNECTION_KEY`)

Add exactly `mcp==1.25.0` to the backend `requirements.txt` (mcp 2.x removed `streamablehttp_client`, so an unpinned `mcp` breaks the import below and every route of that router returns 404 after deployment). Put this one generic helper in `services/gateway.py`; it works for every gateway capability, so write it once and reuse it:

```python
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class GatewayError(Exception):
    """Any failed gateway call. `code` is the tool's error code (e.g. provider_error), or "" when the gateway could not
    be reached or refused the keys (HTTP 401/403)."""

    def __init__(self, message: str, code: str = ""):
        super().__init__(message)
        self.code = code


async def call_gateway(tool: str, arguments: dict) -> dict:
    """Call one gateway tool, e.g. "email.send", with the app's runtime keys. Raises GatewayError on any failure."""
    connection_keys = [v for k, v in os.environ.items() if k.startswith("FUNCSEAUGW_") and k.endswith("_CONNECTION_KEY")]
    try:
        headers = {
            "X-Funcsea-Token": os.environ["FUNCSEAUGW_KONG_TOKEN"],
            "Authorization": f"Bearer {os.environ['FUNCSEAUGW_RT_KEY']}",
            "X-Funcsea-Connection-Key": ",".join(connection_keys),
        }
        async with streamablehttp_client(os.environ["FUNCSEAUGW_BASE_URL"].rstrip("/") + "/mcp", headers=headers) as (r, w, _):
            async with ClientSession(r, w) as session:
                await session.initialize()
                result = await session.call_tool(tool, arguments)
    except Exception as error:  # an HTTP 401/403 or network failure surfaces as an ExceptionGroup
        raise GatewayError(f"{tool}: gateway unavailable ({error!r})") from error
    if result.isError:
        details = result.structuredContent or {}
        raise GatewayError(f"{tool} failed: {details.get('message') or details}", details.get("code", ""))
    return result.structuredContent
```

Sending an email is then a single call (the result is `{"message_id": ..., "status": "queued"}`):

```python
await call_gateway("email.send", {"to": email, "template_id": "signup_confirmation",
                                  "variables": {"name": name}, "idempotency_key": f"signup-{signup.id}"})
```

### Attachments

`email.send` takes `attachments`: a list of `{"filename", "content_base64", "content_type"}` (`filename` must not contain `/`, `\`, `"` or line breaks; `content_type` defaults to `application/octet-stream`, so set it, e.g. `application/pdf`). The decoded total must stay under 10 MiB; a larger or invalid attachment is rejected (`provider_error` / `invalid_input`) and nothing is sent. Attachments work together with `template_id`, and the template body must not claim an attachment that was not passed.

```python
import base64

pdf_bytes = build_invoice_pdf(invoice)  # your own function, see below
await call_gateway("email.send", {
    "to": email, "template_id": "invoice_issued", "variables": {"invoice_no": invoice.no},
    "attachments": [{"filename": f"invoice-{invoice.no}.pdf", "content_type": "application/pdf",
                     "content_base64": base64.b64encode(pdf_bytes).decode()}],
    "idempotency_key": f"invoice-{invoice.id}",
})
```

To generate a PDF in the backend, add `reportlab` to the backend `requirements.txt` (pure Python, so it deploys to Lambda) and keep the file in memory, never on disk. For Chinese text register reportlab's built-in CJK font first: `pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))` (from `reportlab.pdfbase.pdfmetrics` / `reportlab.pdfbase.cidfonts`) and `canvas.setFont("STSong-Light", 12)`.
Generate the file from the stored record each time, so a resend produces the same document.

Rules:
- The app receives these env vars when its preview starts; your own Terminal does not have them. If the preview was started before `select_capabilities`, run the preview again before testing email.
- Pass every field the template declares as `required` in `variables`, and an `idempotency_key` that identifies one business event (e.g. `signup-{signup_id}`, `shipped-{order_id}`), so a retry does not send twice. Never key it by user or email alone, and never include values that change between retries (codes, timestamps): the gateway rejects a reused key with different variables (`IDEMPOTENCY_CONFLICT`). A retry of the same send reuses the key; a deliberate resend that the user asked for (e.g. a "resend" button after a failure) is a new event and needs a new key, such as one with a resend counter (`receipt-{order_id}-{attempt}`).
- Wrap every `call_gateway` call in `except GatewayError` so the main action (e.g. saving a signup) still succeeds. `error.code` empty means the gateway was unreachable or refused the keys: log it, show a generic "email unavailable" message and do not retry. Otherwise it is the tool's error code (e.g. `provider_error`, including rate limits): record it on the email's result so the user can resend.
- Store each email's result (`sent` / `failed`) on the record it belongs to, show the real result in the UI (never "sent" when it failed), and give the user or admin a way to resend a failed email.
- To deliver a file, attach it (see "Attachments" above) or put a long-lived download link in the template; never write "see attachment" without one.
- Validate user-entered fields (recipient, subject, body) in the app. FastAPI returns validation errors as HTTP 422 with `detail` as a list of `{loc, msg}` objects, not a string; handle both in the frontend and show what to fix, not a generic failure.
