"""
经典小说相关API
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from datetime import datetime

from database import get_db
from models import ClassicNovel, ClassicChapter, StyleAnalysis
from services.ai_service import ai_service
from utils.file_parser import FileParser
from config import settings

router = APIRouter(prefix="/api/classic", tags=["经典小说"])


@router.post("/create-novel")
async def create_novel(
    novel_name: str = Form(...),
    author: str = Form(...),
    user_id: int = Form(1),  # 暂时hardcode
    db: Session = Depends(get_db)
):
    """创建经典小说"""
    
    # 检查是否已存在
    existing = db.query(ClassicNovel).filter(
        ClassicNovel.novel_name == novel_name,
        ClassicNovel.author == author
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="该小说已存在")
    
    # 创建小说
    novel = ClassicNovel(
        novel_name=novel_name,
        author=author,
        upload_user_id=user_id
    )
    db.add(novel)
    db.commit()
    db.refresh(novel)
    
    return {
        "message": "小说创建成功",
        "novel_id": novel.novel_id,
        "novel_name": novel.novel_name,
        "author": novel.author
    }


@router.post("/upload-chapter")
async def upload_classic_chapter(
    novel_id: int = Form(...),
    chapter_title: str = Form(...),
    content: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """上传经典小说章节（支持直接粘贴内容或上传文件）"""
    
    # 检查小说是否存在
    novel = db.query(ClassicNovel).filter(
        ClassicNovel.novel_id == novel_id
    ).first()
    
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    
    chapter_content = None
    file_path = None
    
    # 优先使用直接粘贴的内容
    if content:
        chapter_content = content.strip()
        if not chapter_content:
            raise HTTPException(status_code=400, detail="章节内容不能为空")
    
    # 如果没有内容，尝试解析文件
    elif file:
        # 检查文件格式
        if not FileParser.is_supported_format(file.filename):
            raise HTTPException(status_code=400, detail="不支持的文件格式，请上传txt、docx或pdf文件")
        
        # 检查文件大小
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > settings.MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"文件大小超过限制（{settings.MAX_FILE_SIZE} bytes）")
        
        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{file.filename}"
        file_path = os.path.join(settings.UPLOAD_DIR, "classic", filename)
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 解析文件内容
        chapter_content = FileParser.parse_file(file_path)
        if not chapter_content:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(status_code=400, detail="文件解析失败")
    
    else:
        raise HTTPException(status_code=400, detail="请提供章节内容或上传文件")
    
    # 创建章节记录
    chapter = ClassicChapter(
        novel_id=novel.novel_id,
        chapter_title=chapter_title,
        content=chapter_content,
        file_path=file_path if file_path else None
    )
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    
    # 异步调用AI进行分析
    try:
        analysis_result = await ai_service.analyze_classic_chapter(chapter_content)
        
        # 保存分析结果
        analysis = StyleAnalysis(
            chapter_id=chapter.chapter_id,
            writing_style=analysis_result.get("writing_style"),
            techniques=analysis_result.get("techniques"),
            character_portrayal=analysis_result.get("character_portrayal"),
            plot_design=analysis_result.get("plot_design")
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        
    except Exception as e:
        print(f"AI分析失败: {str(e)}")
        analysis = None
    
    return {
        "message": "章节上传成功",
        "chapter_id": chapter.chapter_id,
        "novel_id": novel.novel_id,
        "analysis_completed": analysis is not None
    }


@router.get("/novels")
async def get_classic_novels(db: Session = Depends(get_db)):
    """获取所有经典小说列表"""
    novels = db.query(ClassicNovel).all()
    
    result = []
    for novel in novels:
        chapter_count = db.query(ClassicChapter).filter(
            ClassicChapter.novel_id == novel.novel_id
        ).count()
        
        result.append({
            "novel_id": novel.novel_id,
            "novel_name": novel.novel_name,
            "author": novel.author,
            "chapter_count": chapter_count,
            "created_at": novel.created_at
        })
    
    return result


@router.get("/novel/{novel_id}/chapters")
async def get_novel_chapters(novel_id: int, db: Session = Depends(get_db)):
    """获取小说的所有章节"""
    chapters = db.query(ClassicChapter).filter(
        ClassicChapter.novel_id == novel_id
    ).all()
    
    result = []
    for chapter in chapters:
        analysis = db.query(StyleAnalysis).filter(
            StyleAnalysis.chapter_id == chapter.chapter_id
        ).first()
        
        result.append({
            "chapter_id": chapter.chapter_id,
            "chapter_title": chapter.chapter_title,
            "uploaded_at": chapter.uploaded_at,
            "has_analysis": analysis is not None,
            "content_preview": chapter.content[:200] + "..." if len(chapter.content) > 200 else chapter.content
        })
    
    return result


@router.get("/chapter/{chapter_id}")
async def get_chapter_detail(chapter_id: int, db: Session = Depends(get_db)):
    """获取章节详情和分析结果"""
    chapter = db.query(ClassicChapter).filter(
        ClassicChapter.chapter_id == chapter_id
    ).first()
    
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    analysis = db.query(StyleAnalysis).filter(
        StyleAnalysis.chapter_id == chapter_id
    ).first()
    
    return {
        "chapter_id": chapter.chapter_id,
        "chapter_title": chapter.chapter_title,
        "content": chapter.content,
        "uploaded_at": chapter.uploaded_at,
        "analysis": {
            "writing_style": analysis.writing_style,
            "techniques": analysis.techniques,
            "character_portrayal": analysis.character_portrayal,
            "plot_design": analysis.plot_design
        } if analysis else None
    }

