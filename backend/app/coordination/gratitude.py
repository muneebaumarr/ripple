from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

TemplateId = Literal["kindness", "showing_up"]
GRATITUDE: dict[TemplateId, str] = {
    "kindness": "Thank you for taking the time to give. Your kindness meant a great deal.",
    "showing_up": "Thank you for showing up for someone you have never met.",
}


@dataclass(frozen=True, slots=True)
class Gratitude:
    id: UUID  # Utilization ID. Exactly one message per verified use.
    template_id: TemplateId
    submitted_at: datetime
    status: Literal["pending", "approved", "rejected"] = "pending"
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
