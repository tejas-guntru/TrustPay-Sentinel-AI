import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp


class ExtractedFeature(Base):
    __tablename__ = "extracted_features"
    input_record_id = reference("input_records")
    feature_name = mapped_column(sa.String(255), nullable=False)
    feature_value = mapped_column(sa.JSON(none_as_null=True), nullable=False)
    feature_type = choice("feature_type", "numeric boolean categorical structured")
    extraction_method = mapped_column(sa.String(255), nullable=False)
    extractor_version = mapped_column(sa.String(255), nullable=False)
    confidence = mapped_column(sa.Float, nullable=True)
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
    )
