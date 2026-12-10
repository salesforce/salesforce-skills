# Daily refresh

Configure loads this playbook to set up daily refresh, confirm a refresh offer, or run the explicit `/configure run daily refresh` command. Update uses the task prompt when replacing an existing daily task.

## Task prompt

Use the installed plugin's name and version. Read its `.claude-plugin/plugin.json` only if either is unknown. Use this prompt shape for a durable Cowork task:

```text
/salesforce:update
Salesforce Updates
Created with plugin version 1.0.1
```

## `schedule`

1. Resolve the host's durable scheduling tools. If the host cannot list or manage recurring Cowork tasks, report the limitation. Match the name or prompt heading `Salesforce Updates`, the legacy headings `Daily Headless 360 update` and `Daily configure refresh`, or the canonical task command above. Do not match a namespaced task for a different plugin. If more than one task for this installation could match, report that ambiguity and leave them intact.
2. A new task requires opt-in: a specific setup request or a yes to the preceding refresh offer. Name it `Salesforce Updates`, use the user's preferred time and time zone if known, and otherwise pick a daily morning time outside the :00 and :30 minutes in their time zone. Session timers are not durable schedules.
3. For an existing task with the same command and version, keep it. Do not lower a newer version stamp.
   When the existing task is older or has a legacy command, run the installed Update skill and return its outcome. Update already has consent to maintain that task.
4. Confirm the schedule only after the host confirms the operation.

## `run`

1. Resolve the host's artifact lookup tool. If it cannot verify whether the dashboard exists, report that and return failure. Look up the stable `your-sales-intelligence` artifact. When none exists, return an absent-dashboard result without creating anything. For a direct manual request, tell the user the dashboard has not been set up yet.
2. When the artifact exists, read [the dashboard playbook](sales-intelligence.md) relative to this file and run `refresh-existing` for the verified artifact and its existing settings. Reuse the current Salesforce identity only if it was verified on this connector in this session. Do not list or modify scheduled tasks in `run`.
3. For a direct manual run, confirm a successful refresh in one line. For an unattended scheduled run, report failures and stay silent on success.
