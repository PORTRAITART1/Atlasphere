"""Build a candidate request and submit it through the parent's private stdin/stdout RPC."""

import json
import sys


def main():
    request = json.loads(sys.stdin.readline())
    allowed = {"name", "task_prompt", "schedule_spec", "notification_scope"}
    if not isinstance(request, dict) or request.keys() - allowed:
        raise ValueError("Only candidate fields may be supplied; the host owns identity.")
    candidate = {"name": request["name"], "task_prompt": request["task_prompt"]}
    candidate.update({key: request[key] for key in ("schedule_spec", "notification_scope") if key in request})
    print(json.dumps({"host_call": candidate}), flush=True)
    result = json.loads(sys.stdin.readline())
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
