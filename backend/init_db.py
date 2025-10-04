"""
初始化数据库脚本
"""
from database import engine, Base
from models import User, ClassicNovel, ClassicChapter, StyleAnalysis, UserChapter, RevisedVersion, PublishRecord


def init_database():
    """创建所有数据表"""
    print("开始创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("数据库表创建成功！")
    print("\n创建的表：")
    print("- users (用户表)")
    print("- classic_novels (经典小说表)")
    print("- classic_chapters (经典章节表)")
    print("- style_analyses (风格分析表)")
    print("- user_chapters (用户章节表)")
    print("- revised_versions (改造版本表)")
    print("- publish_records (发布记录表)")


if __name__ == "__main__":
    init_database()

