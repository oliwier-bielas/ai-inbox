import base64


def decode_body(data: str) -> str:
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")


def extract_body(part: dict) -> str | None:
    is_plain_text = part.get("mimeType") == "text/plain"
    is_attachment = bool(part.get("filename"))
    data = part.get("body", {}).get("data")

    if is_plain_text and not is_attachment and data:
        return decode_body(data)

    for child in part.get("parts", []):
        body = extract_body(child)
        if body:
            return body

    return None
