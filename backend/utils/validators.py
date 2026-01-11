def validate_summary_request(data):
    errors = []

    if not isinstance(data, dict):
        errors.append("Invalid request body")

    length = data.get("length")
    if length not in ("short", "medium", "long"):
        errors.append("Invalid summary length")

    summary_type = data.get("type")
    if summary_type not in ("paragraph", "bullet"):
        errors.append("Invalid summary type")

    level = data.get("level")
    if level not in ("concise", "detailed"):
        errors.append("Invalid detail level")

    return errors
