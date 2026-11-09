---
name: automations
description: Prepare a scheduled-task configuration card when the user wants Atoms to repeat work in this Chat. Handle setup yourself; do not run the work now or build scheduling inside the generated app.
alwaysApply: false
roles: [Mike, Alex, Adrian]
---

# Automations

Use this Skill for work Atoms should repeat on a schedule in the current Chat.
Requests to build scheduling inside a generated app are ordinary development tasks.
An already confirmed automatic run performs its work; it must not propose another card.

1. Use the current conversation to understand the work. Ask only for missing task
   essentials, such as the target or desired result, using `ClarificationTool.ask`
   or `ask_batch`. Normally combine these into one clarification round.
2. Never ask for frequency, execution time, timezone or notification preferences;
   the user fills missing settings in the editable card. Preserve settings already
   supplied. Omit `notification_scope` unless explicitly requested. Include timezone
   only when explicitly given; never infer it from language, location, server time
   or examples.
3. As soon as the task is clear, execute this Skill's `scripts/propose.py` alone
   through `Terminal.run`, using the JSON stdin form below. Do not ask permission
   to draft the card. Use the absolute workspace path from this Skill's index.
4. The script calls the current role's trusted host. Only a persisted candidate ACK
   means success. On error, report that this attempt was not confirmed saved;
   do not claim success or fall back to a business tool.
5. On success, the platform immediately ends this turn without further text.
   Do not call a reply or completion tool alongside the script.
   `PROPOSED` is only a saved candidate, not a created task. Do not execute its work now.
   Submit and Skip both create the task; Skip uses the original candidate and defaults,
   never cancellation.

For a capability question, answer briefly. If an explanation is needed before a
Question, use `RoleZero.reply_to_human` without ending the run. A native tool-call
lead-in appears in the working process; it is not a user-facing explanation.

## Script invocation

Call `Terminal.run` in the foreground with the following `cmd` (replace the path
with the workspace path shown in the index):

```sh
python /workspace/.atoms/skills/automations/scripts/propose.py <<'JSON'
{"name":"Daily check","task_prompt":"Check the requested source and summarize changes."}
JSON
```

Do not edit the script, add shell commands or Python options, or run it in the
background. A missing or modified script requires redeploying the Skill.

## Candidate arguments

- `name`: short title, 1–128 characters.
- `task_prompt`: work for each run, including necessary context, 1–20000 characters;
  describe the actual work, not the instruction to create a schedule.
- `schedule_spec`: optional object. Omit it when unknown. Known recurrence uses
  `kind="RECURRENCE"`, positive `interval`, `unit=HOUR/DAY/WEEK/MONTH/YEAR`.
  HOUR uses `minute` (0–59); other units use `time_of_day` (HH:MM).
  WEEK also uses `weekdays` (MON..SUN), MONTH uses `day_of_month`, YEAR uses
  `day_of_month` and `month`. Only include an explicitly supplied IANA `timezone`;
  otherwise the card uses the browser timezone. Leave `anchor_date` unset.
- `notification_scope`: optional `IMPORTANT_UPDATES` or `FAILED_ONLY`; omit if unknown.

Do not supply Chat IDs, user IDs, roles, source turns or execution coordinates.
The platform binds these facts. If this Skill is unavailable, explain that setup
cannot proceed; do not turn a setup request into an immediate execution.
