import re

def to_bullet_points(text: str) -> str:
    """
    Convert paragraph summary into bullet points safely
    """
    # Split by sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)

    bullets = []
    for s in sentences:
        s = s.strip()
        if len(s) > 20:  # avoid tiny fragments
            bullets.append(f"- {s}")

    return "\n".join(bullets)
