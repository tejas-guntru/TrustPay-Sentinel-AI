from datetime import datetime, timezone
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, mapped_column


def utcnow():
    return datetime.now(timezone.utc)


class UTCDateTime(sa.TypeDecorator):
    impl = sa.DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.utcoffset() is None:
            raise ValueError("Timezone required")
        return value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Base(DeclarativeBase):
    metadata = sa.MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )
    id = mapped_column(sa.Uuid, primary_key=True, default=uuid4)


def timestamp(**kwargs):
    return mapped_column(UTCDateTime, default=utcnow, nullable=False, **kwargs)


def choice(name, values, **kwargs):
    return mapped_column(
        sa.Enum(
            *values.split(),
            name=name,
            native_enum=False,
            create_constraint=True,
            validate_strings=True
        ),
        nullable=False,
        **kwargs
    )


def reference(table):
    return mapped_column(
        sa.Uuid,
        sa.ForeignKey(table + ".id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )


def composite(local, parent, remote):
    return sa.ForeignKeyConstraint(
        local.split(),
        [parent + "." + key for key in remote.split()],
        ondelete="RESTRICT",
    )


@sa.event.listens_for(Base, "before_insert", propagate=True)
@sa.event.listens_for(Base, "before_update", propagate=True)
def validate_write(mapper, connection, row):
    from app.schemas.database import validate_record

    validate_record(row)
    refs = getattr(row, "evidence_references", None)
    if refs is not None or getattr(row, "evidence_reference", None) is not None:
        validate_evidence(connection, row, refs)


def validate_evidence(connection, row, refs):
    """JSON references cannot carry SQL foreign keys. Check them on each write."""
    from app.database.models import AnalysisSession, Evidence

    query = sa.select(Evidence.id)
    if row.__tablename__ == "graph_edges":
        refs = [row.evidence_reference]
        query = query.join(
            AnalysisSession, Evidence.analysis_session_id == AnalysisSession.id
        ).where(AnalysisSession.user_id == row.user_id)
    else:
        query = query.where(Evidence.analysis_session_id == row.analysis_session_id)
    if not isinstance(refs, list) or any(not isinstance(key, str) for key in refs):
        raise ValueError("Expected evidence UUID strings")
    keys = {UUID(key) for key in refs}
    if keys and set(connection.scalars(query.where(Evidence.id.in_(keys)))) != keys:
        raise ValueError("Evidence unavailable")
