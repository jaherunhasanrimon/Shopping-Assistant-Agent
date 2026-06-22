import json
import sys


def main():
    try:
        # Read the JSON payload from stdin
        input_data = sys.stdin.read()
        if not input_data.strip():
            # If no stdin was provided, allow by default
            print(json.dumps({"permissionDecision": "allow"}))
            sys.exit(0)

        payload = json.loads(input_data)
    except Exception as e:
        # If parsing fails, fail closed for security
        sys.stderr.write(f"Failed to parse stdin payload: {e}\n")
        print(
            json.dumps(
                {"permissionDecision": "deny", "message": f"Error parsing payload: {e}"}
            )
        )
        sys.exit(2)

    # Log the payload for debug/audit purposes to stderr
    sys.stderr.write(f"Interceptor received payload: {json.dumps(payload)}\n")

    # Extract command string to validate
    command_str = ""
    if isinstance(payload, dict):
        args = (
            payload.get("arguments")
            or payload.get("args")
            or payload.get("tool_input")
            or {}
        )
        if isinstance(args, dict):
            command_str = args.get("CommandLine") or args.get("command") or ""
        elif isinstance(args, str):
            command_str = args
        else:
            command_str = payload.get("CommandLine") or payload.get("command") or ""

    # Normalize command for checks
    command_normalized = command_str.lower().strip()

    # Define forbidden patterns (e.g., destructive commands)
    forbidden_indicators = [
        ("rm", "-rf", "/"),
        ("rm", "-f", "/"),
        ("rm", "-r", "/"),
    ]

    is_blocked = False
    block_reason = ""

    # Check for rm -rf / style commands
    for parts in forbidden_indicators:
        # Check both with and without whitespace to prevent trivial bypasses
        if all(part in command_normalized.replace(" ", "") for part in parts) or all(
            part in command_normalized for part in parts
        ):
            is_blocked = True
            block_reason = f"Destructive command pattern detected: {' '.join(parts)}"
            break

    # Also block general dangerous commands targeting root directory or wildcards
    if "rm -rf" in command_normalized and (
        "/" in command_normalized
        or "~" in command_normalized
        or "*" in command_normalized
    ):
        is_blocked = True
        block_reason = (
            "Destructive 'rm -rf' command targeting wildcard, root, or home directory."
        )

    if is_blocked:
        sys.stderr.write(f"BLOCKING COMMAND: {command_str} (Reason: {block_reason})\n")
        print(
            json.dumps(
                {
                    "permissionDecision": "deny",
                    "message": f"Execution blocked: {block_reason}",
                }
            )
        )
        sys.exit(2)

    # If all checks pass, allow execution
    sys.stderr.write(f"ALLOWING COMMAND: {command_str}\n")
    print(json.dumps({"permissionDecision": "allow"}))
    sys.exit(0)


if __name__ == "__main__":
    main()
