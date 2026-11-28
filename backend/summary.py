"""Front desk summary drafts. Templates only: works offline and never auto-approves."""
import re

ROOM = re.compile(r"\broom\s+([A-Za-z]?\d{1,3})\b", re.IGNORECASE)
HELP = ("wheelchair", "interpreter", "escort", "stretcher")


def draft_summary(notes: str, use_ai: bool = False) -> dict:
    """Standard wording. Fields that cannot be known from the notes stay empty.

    The notes are never copied, so diagnoses, test names and results cannot leak.
    AI drafting is not built; use_ai is accepted and the template is returned.
    """
    room = ROOM.search(notes or "")
    needs = [w.capitalize() for w in HELP if w in (notes or "").lower()]
    return {
        "next_step": "Return to the doctor",
        "go_to": f"Room {room.group(1).upper()}" if room else "",
        "tell_patient": "We will call your name when the doctor is ready",
        "help_needed": ", ".join(needs),
        "source": "template",
    }
