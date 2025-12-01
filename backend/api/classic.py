"""
经典小说学习相关API - 全新交互设计
只保存写作纲领，不保存章节内容
"""
from fastapi import APIRouter, Depends, Form, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from database import get_db
from models import ClassicNovel, User
from services.ai_service import ai_service, get_user_ai_service
from utils.auth import get_current_user

router = APIRouter(prefix="/api/classic", tags=["经典学习"])


@router.post("/create-novel")
async def create_novel(
    novel_name: str = Form(...),
    author: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建经典小说"""
    novel = ClassicNovel(
        novel_name=novel_name,
        author=author,
        upload_user_id=current_user.user_id,
        writing_guidelines=None,
        chapters_analyzed=0
    )
    db.add(novel)
    db.commit()
    db.refresh(novel)
    
    return {
        "message": "小说创建成功",
        "novel_id": novel.novel_id
    }


@router.post("/novel/{novel_id}/analyze-chapter")
async def analyze_and_merge_chapter(
    novel_id: int,
    content: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    分析章节并合并到写作纲领（不保存章节内容）
    
    流程：
    1. 临时分析章节内容
    2. 智能合并到现有纲领（去重）
    3. 更新小说的写作纲领
    4. 不保存章节内容
    """
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    # 获取小说
    novel = db.query(ClassicNovel).filter(
        ClassicNovel.novel_id == novel_id
    ).first()
    
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    
    try:
        # 1. 分析新章节
        print(f"📖 开始分析《{novel.novel_name}》的章节...")
        new_analysis = await user_ai_service.analyze_classic_chapter(content)
        
        # 2. 智能合并到现有纲领
        print(f"🔄 合并到现有纲领...")
        updated_guidelines = await user_ai_service.merge_chapter_to_guidelines(
            novel_name=novel.novel_name,
            author=novel.author,
            existing_guidelines=novel.writing_guidelines,
            new_chapter_analysis=new_analysis
        )
        
        # 3. 更新数据库
        novel.writing_guidelines = updated_guidelines
        novel.chapters_analyzed = (novel.chapters_analyzed or 0) + 1
        novel.last_analyzed_at = datetime.now()
        novel.updated_at = datetime.now()
        db.commit()
        
        print(f"✅ 纲领更新成功！已分析 {novel.chapters_analyzed} 个章节")
        
        return {
            "message": f"章节分析完成，写作纲领已更新",
            "novel_id": novel.novel_id,
            "chapters_analyzed": novel.chapters_analyzed,
            "guidelines": updated_guidelines
        }
        
    except Exception as e:
        db.rollback()
        print(f"❌ 分析失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/novels")
async def get_classic_novels(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取所有经典小说列表"""
    novels = db.query(ClassicNovel).all()
    
    result = []
    for novel in novels:
        result.append({
            "novel_id": novel.novel_id,
            "novel_name": novel.novel_name,
            "author": novel.author,
            "chapters_analyzed": novel.chapters_analyzed or 0,
            "has_guidelines": novel.writing_guidelines is not None,
            "last_analyzed_at": novel.last_analyzed_at,
            "created_at": novel.created_at,
            "updated_at": novel.updated_at
        })
    
    return result


@router.get("/novel/{novel_id}/guidelines")
async def get_novel_guidelines(
    novel_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取小说的写作纲领"""
    novel = db.query(ClassicNovel).filter(
        ClassicNovel.novel_id == novel_id
    ).first()
    
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    
    return {
        "novel_id": novel.novel_id,
        "novel_name": novel.novel_name,
        "author": novel.author,
        "chapters_analyzed": novel.chapters_analyzed or 0,
        "last_analyzed_at": novel.last_analyzed_at,
        "writing_guidelines": novel.writing_guidelines,
        "has_guidelines": novel.writing_guidelines is not None
    }


@router.delete("/novel/{novel_id}")
async def delete_novel(
    novel_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除经典小说"""
    novel = db.query(ClassicNovel).filter(
        ClassicNovel.novel_id == novel_id
    ).first()
    
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    
    db.delete(novel)
    db.commit()
    
    return {"message": "删除成功"}