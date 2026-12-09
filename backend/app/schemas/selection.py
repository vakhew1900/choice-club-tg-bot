from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

from app.constants import EventStatus, MAX_PROPOSAL_TITLE_LEN, SelectionMode


class EventModeRequest(BaseModel):
    status: EventStatus
    selection_mode: SelectionMode | None = None

    @model_validator(mode="after")
    def validate_mode_for_status(self) -> "EventModeRequest":
        if self.status == EventStatus.DECIDED:
            raise ValueError("Use /decide endpoint to mark an event as decided.")
        if self.status == EventStatus.SELECTING and self.selection_mode is None:
            raise ValueError("selection_mode is required when status is 'selecting'.")
        if self.status == EventStatus.COLLECTING and self.selection_mode is not None:
            raise ValueError("selection_mode must be null when returning to 'collecting'.")
        return self


class VoteRequest(BaseModel):
    proposal_id: UUID


class PikucoSubmitRequest(BaseModel):
    winner_proposal_id: UUID
    scores: dict[UUID, int] = Field(min_length=1)

    @field_validator("scores")
    @classmethod
    def validate_non_negative_scores(cls, value: dict[UUID, int]) -> dict[UUID, int]:
        for proposal_id, wins in value.items():
            if wins < 0:
                raise ValueError(f"Score for proposal {proposal_id} cannot be negative.")
        return value


class DecideEventRequest(BaseModel):
    winner_proposal_id: UUID | None = None
    direct_winner_title: str | None = Field(default=None, max_length=MAX_PROPOSAL_TITLE_LEN)

    @field_validator("direct_winner_title")
    @classmethod
    def strip_direct_winner(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_exactly_one_choice(self) -> "DecideEventRequest":
        has_id = self.winner_proposal_id is not None
        has_direct = self.direct_winner_title is not None
        if has_id == has_direct:
            raise ValueError("Provide exactly one of winner_proposal_id or direct_winner_title.")
        return self
