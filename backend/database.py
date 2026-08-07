"""
SQLite 数据库模型 (SQLAlchemy)
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Session, relationship
from backend.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), default="")
    source_filename = Column(String(200), default="")
    email = Column(String(200), default="")
    phone = Column(String(100), default="")
    photo_path = Column(String(500), default="")
    education = Column(JSON, default=list)
    experience = Column(JSON, default=list)   # 工作经历 + 实习经历
    projects = Column(JSON, default=list)
    skills = Column(JSON, default=list)
    self_eval = Column(Text, default="")
    template_id = Column(Integer, default=1)
    raw_data = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    analyses = relationship("JDAnalysis", back_populates="resume", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "source_filename": self.source_filename or "",
            "email": self.email,
            "phone": self.phone,
            "photo_path": self.photo_path,
            "education": self.education or [],
            "experience": self.experience or [],
            "projects": self.projects or [],
            "skills": self.skills or [],
            "self_eval": self.self_eval or "",
            "template_id": self.template_id,
            "raw_data": self.raw_data or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class JDAnalysis(Base):
    __tablename__ = "jd_analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    company_name = Column(String(200), default="")
    jd_title = Column(String(200), default="")
    jd_content = Column(Text, default="")
    match_score = Column(Integer, default=0)
    interview_status = Column(String(50), default="")  # pending (待面试) / interviewed (已面试)
    interview_score = Column(Integer, default=0)
    interview_report = Column(JSON, default=dict)
    analysis = Column(JSON, default=dict)
    interview_prep = Column(JSON, default=dict)
    greeting = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    resume = relationship("Resume", back_populates="analyses")

    def to_dict(self):
        return {
            "id": self.id,
            "resume_id": self.resume_id,
            "company_name": self.company_name or "",
            "jd_title": self.jd_title,
            "jd_content": self.jd_content,
            "match_score": self.match_score,
            "interview_status": self.interview_status or "",
            "interview_score": self.interview_score or 0,
            "interview_report": self.interview_report or {},
            "analysis": self.analysis or {},
            "interview_prep": self.interview_prep or {},
            "greeting": self.greeting or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(engine)


def get_session():
    """获取数据库会话"""
    return Session(engine)


from contextlib import contextmanager


@contextmanager
def db_session():
    """数据库会话上下文管理器，自动 commit/rollback/close"""
    session = Session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
