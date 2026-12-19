import sqlalchemy as sa
from sqlalchemy.orm import mapped_column
from app.database.base import Base, reference, choice, timestamp


class Evidence(Base):
    sealed = mapped_column(sa.LargeBinary)
    __tablename__ = "evidence_records"
    analysis_session_id = reference("analysis_sessions")
    evidence_type = choice(
        "evidence_type",
        "screenshot qr_image invoice payment_receipt message transcript transaction_reference",
    )
    storage_reference = mapped_column(sa.String(255), nullable=False)
    original_filename_sanitized = mapped_column(sa.String(255), nullable=True)
    mime_type = mapped_column(sa.String(255), nullable=True)
    file_size_bytes = mapped_column(sa.BigInteger, nullable=True)
    sha256_hash = mapped_column(sa.String(255), nullable=True)
    integrity_status = mapped_column(sa.String(255), nullable=False)
    collected_at = timestamp()
    created_at = timestamp()
    __table_args__ = (
        sa.CheckConstraint("file_size_bytes >= 0", name="size"),
        sa.CheckConstraint(
            "length(sha256_hash)=64 AND replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(lower(sha256_hash),'0',''),'1',''),'2',''),'3',''),'4',''),'5',''),'6',''),'7',''),'8',''),'9',''),'a',''),'b',''),'c',''),'d',''),'e',''),'f','')=''",
            name="hash",
        ),
        sa.CheckConstraint(
            "length(storage_reference) BETWEEN 1 AND 255 AND storage_reference NOT LIKE '%?%' AND storage_reference NOT LIKE '%@%' AND storage_reference NOT LIKE '%:%' AND storage_reference NOT LIKE '%=%'",
            name="opaque",
        ),
    )
