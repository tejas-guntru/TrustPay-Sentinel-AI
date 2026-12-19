import sqlalchemy as sa
from sqlalchemy.orm import mapped_column, relationship
from app.database.base import Base, reference, choice, timestamp


class InputRecord(Base):
    __tablename__ = "input_records"
    analysis_session_id = reference("analysis_sessions")
    input_type = choice(
        "input_type",
        "manual_payment upi_id upi_link qr_code sms scam_message screenshot invoice payment_receipt voice_transcript url",
    )
    input_source = mapped_column(sa.String(255), nullable=False)
    sanitized_content = mapped_column(sa.Text, nullable=True)
    normalized_data = mapped_column(sa.JSON(none_as_null=True), nullable=False)
    content_hash = mapped_column(sa.String(255), nullable=True)
    validation_status = mapped_column(sa.String(255), nullable=False)
    validation_errors = mapped_column(sa.JSON(none_as_null=True), nullable=True)
    created_at = timestamp()
    extracted_features = relationship("ExtractedFeature", passive_deletes="all")
