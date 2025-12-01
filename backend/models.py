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
    password_hash = Column(String(255), nullable=False)  # 加密后的密码
    is_active = Column(Boolean, default=True)  # 账号状态
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    classic_novels = relationship("ClassicNovel", back_populates="uploader")
    user_chapters = relationship("UserChapter", back_populates="user")
    publish_records = relationship("PublishRecord", back_populates="user")
    novel_outlines = relationship("NovelOutline", back_populates="user")
    ai_configs = relationship("UserAIConfig", back_populates="user", cascade="all, delete-orphan")


class ClassicNovel(Base):
    """经典小说表 - 只保存写作纲领，不保存章节内容"""
    __tablename__ = "classic_novels"
    
    novel_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    novel_name = Column(String(200), nullable=False)
    author = Column(String(100))
    upload_user_id = Column(Integer, ForeignKey("users.user_id"))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 写作纲领（动态更新）
    writing_guidelines = Column(JSON)  # 完整的写作纲领
    chapters_analyzed = Column(Integer, default=0)  # 已分析的章节数
    last_analyzed_at = Column(DateTime)  # 最后一次分析时间
    
    # 关系
    uploader = relationship("User", back_populates="classic_novels")


# 注意：ClassicChapter 和 StyleAnalysis 表已废弃，不再使用
# 现在直接在 ClassicNovel 中保存动态更新的写作纲领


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


class ChatMessage(Base):
    """聊天消息表"""
    __tablename__ = "chat_messages"
    
    message_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)  # 可选，暂时允许为空
    role = Column(String(20), nullable=False)  # user 或 assistant
    content = Column(Text, nullable=False)  # 消息内容
    created_at = Column(DateTime, default=datetime.now)
    
    # 可以添加关系，但暂时不需要
    # user = relationship("User")


class UserAIConfig(Base):
    """用户AI配置表 - 存储每个用户的大模型配置"""
    __tablename__ = "user_ai_configs"
    
    config_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    provider = Column(String(50), nullable=False)  # 'openai', 'dashscope', 'wenxin'
    api_key = Column(String(500), nullable=False)  # API密钥（加密存储）
    api_base_url = Column(String(255))  # 可选：自定义API地址
    model_name = Column(String(100), nullable=False)  # 使用的模型名称
    is_active = Column(Boolean, default=False)  # 是否为当前使用的配置
    config_name = Column(String(100))  # 配置名称（用户自定义）
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关系
    user = relationship("User", back_populates="ai_configs")

