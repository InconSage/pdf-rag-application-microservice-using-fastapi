from sqlalchemy import (
    Column,
    String,
    Integer,
    ForeignKey,
    PrimaryKeyConstraint,
    UniqueConstraint,
    CheckConstraint,
    Float,
    DateTime,
    Boolean,
    Text,
    func
)
from sqlalchemy.orm import relationship
from database.db import Base
from datetime import datetime, timezone



class Corpus(Base):
    __tablename__ = "rag_doc"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_name = Column(Text, nullable=False) 
    original_name = Column(Text, nullable=False)
    text_content=Column(Text, nullable=False)
    file_path=Column(Text, nullable=False)
    
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
    # ✅ Combine table constraints properly
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_corpus_id"),
       
    )
    def __repr__(self):
        return f"<Corpus(id={self.id})>"

