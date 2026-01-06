from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pathlib import Path

# -------------------------------------------------------------------
# 📂 Local DB file (same folder or project root)
# -------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "rag.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

# -------------------------------------------------------------------
# ⚙️ Engine
# -------------------------------------------------------------------
engine = create_engine(
    DATABASE_URL,
    echo=True,   # SQL logs (turn off later)
    connect_args={"check_same_thread": False}
)

# -------------------------------------------------------------------
# 🧵 Session
# -------------------------------------------------------------------
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# -------------------------------------------------------------------
# 🧱 Base
# -------------------------------------------------------------------
Base = declarative_base()

# -------------------------------------------------------------------
# 💾 FastAPI dependency
# -------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()