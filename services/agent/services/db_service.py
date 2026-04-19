from sqlmodel import SQLModel, create_engine, Field, Session, select
from typing import Optional, List
from datetime import datetime
from core.config import settings

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    action: str
    details: str
    status: str

class DBService:
    def __init__(self):
        self.engine = create_engine(settings.DATABASE_URL.replace("+aiosqlite", ""))
        SQLModel.metadata.create_all(self.engine)

    def log_action(self, action: str, details: str, status: str = "SUCCESS"):
        with Session(self.engine) as session:
            log = AuditLog(action=action, details=details, status=status)
            session.add(log)
            session.commit()

    def get_logs(self, limit: int = 100) -> List[AuditLog]:
        with Session(self.engine) as session:
            statement = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)
            results = session.exec(statement)
            return results.all()

db_service = DBService()
