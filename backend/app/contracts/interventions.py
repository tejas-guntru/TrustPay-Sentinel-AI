from typing import Literal
from pydantic import Field, StrictBool

from .common import Contract, Refs, Text
from .enums import Action, InterventionType


class InterventionRecommendation(Contract):
    intervention_type: InterventionType
    recommendation_status: Literal["pending","displayed","acknowledged","resolved","expired","cancelled"]
    warning_message: Text
    verification_questions: list[Text] = Field(max_length=8)
    recommended_action: Action
    evidence_references: Refs
    requires_user_confirmation: StrictBool
