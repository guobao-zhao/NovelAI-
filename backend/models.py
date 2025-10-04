"""
数据库模型定义
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    classic_novels = relationship("ClassicNovel", back_populates="uploader")
    user_chapters = relationship("UserChapter", back_populates="user")
    publish_records = relationship("PublishRecord", back_populates="user")
    novel_outlines = relationship("NovelOutline", back_populates="user")


class ClassicNovel(Base):
    """经典小说表"""
    __tablename__ = "classic_novels"
    
    novel_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    novel_name = Column(String(200), nullable=False)
    author = Column(String(100))
    upload_user_id = Column(Integer, ForeignKey("users.user_id"))
    created_at = Column(DateTime, default=datetime.now)
    
    # 关系
    uploader = relationship("User", back_populates="classic_novels")
    chapters = relationship("ClassicChapter", back_populates="novel", cascade="all, delete-orphan")


class ClassicChapter(Base):
    """经典章节表"""
    __tablename__ = "classic_chapters"
    
    chapter_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    novel_id = Column(Integer, ForeignKey("classic_novels.novel_id"))
    chapter_title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    file_path = Column(String(500))
    uploaded_at = Column(DateTime, default=datetime.now)
    
    # 关系
    novel = relationship("ClassicNovel", back_populates="chapters")
    analysis = relationship("StyleAnalysis", back_populates="chapter", uselist=False)


class StyleAnalysis(Base):
    """风格分析表"""
    __tablename__ = "style_analyses"
    
    analysis_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    chapter_id = Column(Integer, ForeignKey("classic_chapters.chapter_id"), unique=True)
    writing_style = Column(JSON)  # 写作风格（JSON格式）
    techniques = Column(JSON)     # 写作技巧（JSON格式）
    character_portrayal = Column(JSON)  # 人物刻画（JSON格式）
    plot_design = Column(JSON)    # 剧情设定（JSON格式）
    created_at = Column(DateTime, default=datetime.now)
    
    # 关系
    chapter = relationship("ClassicChapter", back_populates="analysis")


class UserChapter(Base):
    """用户章节表"""
    __tablename__ = "user_chapters"
    
    user_chapter_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"))
    chapter_title = Column(String(200), nullable=False)
    original_content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    user = relationship("User", back_populates="user_chapters")
    revised_versions = relationship("RevisedVersion", back_populates="user_chapter", cascade="all, delete-orphan")


class RevisedVersion(Base):
    """改造版本表"""
    __tablename__ = "revised_versions"
    
    version_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_chapter_id = Column(Integer, ForeignKey("user_chapters.user_chapter_id"))
    revised_content = Column(Text, nullable=False)
    style_reference = Column(String(200))  # 参考风格
    revision_notes = Column(Text)  # 改造说明
    created_at = Column(DateTime, default=datetime.now)
    is_published = Column(Boolean, default=False)
    version_number = Column(Integer, default=1)  # 版本号（1-3）
    
    # 关系
    user_chapter = relationship("UserChapter", back_populates="revised_versions")
    publish_records = relationship("PublishRecord", back_populates="version")


class PublishRecord(Base):
    """发布记录表"""
    __tablename__ = "publish_records"
    
    publish_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"))
    version_id = Column(Integer, ForeignKey("revised_versions.version_id"))
    published_at = Column(DateTime, default=datetime.now)
    platform_url = Column(String(500))  # 发布平台链接
    
    # 关系
    user = relationship("User", back_populates="publish_records")
    version = relationship("RevisedVersion", back_populates="publish_records")


class NovelOutline(Base):
    """小说大纲表"""
    __tablename__ = "novel_outlines"
    
    outline_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"))
    novel_title = Column(String(200), nullable=False)
    original_outline = Column(Text, nullable=False)  # 原始大纲
    optimized_outline = Column(Text)  # AI优化后的大纲
    world_setting = Column(JSON)  # 世界观设定（势力、门派等）
    power_system = Column(JSON)  # 实力等级系统
    character_profiles = Column(JSON)  # 主要角色设定
    plot_structure = Column(JSON)  # 情节结构
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    user = relationship("User", back_populates="novel_outlines")

