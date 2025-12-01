"""
用户章节相关API
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
import os
import shutil
import json
from datetime import datetime

from database import get_db
from models import UserChapter, RevisedVersion, ClassicNovel, NovelOutline, User
from services.ai_service import ai_service, get_user_ai_service, AIService
from utils.file_parser import FileParser
from utils.auth import get_current_user
from config import settings

router = APIRouter(prefix="/api/user-chapter", tags=["用户章节"])


class ReviseRequest(BaseModel):
    """改造请求模型"""
    use_guidelines: bool = True
    source_content: Optional[str] = None
    user_suggestions: Optional[str] = None


@router.post("/upload")
async def upload_user_chapter(
    chapter_title: str = Form(...),
    file: Optional[UploadFile] = File(None),
    content: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传用户章节（支持文件上传或直接粘贴文本）"""
    
    chapter_content = None
    file_path = None
    
    # 处理文件上传
    if file:
        if not FileParser.is_supported_format(file.filename):
            raise HTTPException(status_code=400, detail="不支持的文件格式")
        
        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{file.filename}"
        file_path = os.path.join(settings.UPLOAD_DIR, "user", filename)
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 解析文件
        chapter_content = FileParser.parse_file(file_path)
        if not chapter_content:
            os.remove(file_path)
            raise HTTPException(status_code=400, detail="文件解析失败")
    
    # 或者使用直接粘贴的内容
    elif content:
        chapter_content = content
    else:
        raise HTTPException(status_code=400, detail="请上传文件或粘贴内容")
    
    # 创建用户章节记录
    user_chapter = UserChapter(
        user_id=current_user.user_id,
        chapter_title=chapter_title,
        original_content=chapter_content
    )
    db.add(user_chapter)
    db.commit()
    db.refresh(user_chapter)
    
    return {
        "message": "章节上传成功",
        "user_chapter_id": user_chapter.user_chapter_id,
        "chapter_title": chapter_title,
        "content_length": len(chapter_content)
    }


@router.post("/{user_chapter_id}/revise")
async def revise_chapter(
    user_chapter_id: int,
    request: ReviseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    reference_novel_id: Optional[int] = None,
    outline_id: Optional[int] = None,
):
    """改造用户章节（支持使用写作纲领或传统章节分析）"""
    
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    use_guidelines = request.use_guidelines
    source_content = request.source_content
    user_suggestions = request.user_suggestions
    
    # 获取用户章节
    user_chapter = db.query(UserChapter).filter(
        UserChapter.user_chapter_id == user_chapter_id
    ).first()
    
    if not user_chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    # 管理版本数量：最多保留3个版本
    existing_versions = db.query(RevisedVersion).filter(
        RevisedVersion.user_chapter_id == user_chapter_id
    ).order_by(RevisedVersion.created_at.asc()).all()
    
    if len(existing_versions) >= 3:
        # 删除最早的版本
        db.delete(existing_versions[0])
        db.commit()
    
    # 确定要改造的内容（原文或已改造的内容）
    content_to_revise = source_content if source_content else user_chapter.original_content
    
    # 构建风格知识
    style_knowledge = ""
    novel_name = None
    
    if reference_novel_id:
        # 使用指定小说的风格
        novel = db.query(ClassicNovel).filter(
            ClassicNovel.novel_id == reference_novel_id
        ).first()
        
        if novel:
            novel_name = novel.novel_name
            
            # 使用写作纲领
            if novel.writing_guidelines:
                guidelines = novel.writing_guidelines
                style_knowledge += f"\n【{novel.novel_name} - 作家级写作纲领】\n"
                style_knowledge += f"作者：{novel.author}\n"
                style_knowledge += f"已分析章节数：{novel.chapters_analyzed or 0}\n\n"
                
                if isinstance(guidelines, dict):
                    if guidelines.get("core_style"):
                        style_knowledge += f"📖 核心风格：\n{json.dumps(guidelines['core_style'], ensure_ascii=False, indent=2)}\n\n"
                    if guidelines.get("key_techniques"):
                        style_knowledge += f"✨ 关键技巧：\n{json.dumps(guidelines['key_techniques'], ensure_ascii=False, indent=2)}\n\n"
                    if guidelines.get("character_methods"):
                        style_knowledge += f"👥 人物刻画：\n{json.dumps(guidelines['character_methods'], ensure_ascii=False, indent=2)}\n\n"
                    if guidelines.get("plot_principles"):
                        style_knowledge += f"📈 剧情设计：\n{json.dumps(guidelines['plot_principles'], ensure_ascii=False, indent=2)}\n\n"
                    if guidelines.get("practical_tips"):
                        style_knowledge += f"💡 实用建议：\n{json.dumps(guidelines['practical_tips'], ensure_ascii=False, indent=2)}\n\n"
            else:
                style_knowledge += f"\n【{novel.novel_name}】\n"
                style_knowledge += f"该小说还没有分析章节，请先上传章节进行分析。\n"
    else:
        # 使用所有经典小说的综合风格
        novels = db.query(ClassicNovel).filter(
            ClassicNovel.writing_guidelines.isnot(None)
        ).limit(3).all()
        
        if novels:
            style_knowledge += "\n【综合经典风格】\n"
            for novel in novels:
                style_knowledge += f"\n《{novel.novel_name}》（{novel.author}）\n"
                if novel.writing_guidelines and isinstance(novel.writing_guidelines, dict):
                    core = novel.writing_guidelines.get("core_style", {})
                    if core:
                        style_knowledge += f"风格特点: {json.dumps(core, ensure_ascii=False)}\n"
    
    # 获取小说大纲信息（如果指定）
    outline_context = ""
    if outline_id:
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if outline and outline.optimized_outline:
            outline_context = f"\n\n【小说大纲参考】\n"
            outline_context += f"小说名：{outline.novel_title}\n"
            outline_context += f"大纲：{outline.optimized_outline[:500]}...\n"
            
            if outline.power_system:
                outline_context += f"\n实力体系：{outline.power_system}\n"
    
    if not style_knowledge:
        style_knowledge = "请先上传经典小说章节以建立风格知识库"
    
    # 组合风格知识和大纲信息
    full_context = style_knowledge + outline_context
    
    # 添加用户的意见和建议
    if user_suggestions and user_suggestions.strip():
        full_context += f"\n\n【用户特别要求】\n{user_suggestions}\n"
    
    # 调用AI改造（使用用户专属的AI服务）
    try:
        revised_content = await user_ai_service.revise_user_chapter(
            content_to_revise,
            full_context,
            novel_name
        )
        
        # 格式化内容：添加段落首行缩进
        formatted_content = user_ai_service.format_chapter_content(revised_content)
        
        # 计算新版本号
        current_version_count = len(existing_versions)
        new_version_number = min(current_version_count + 1, 3)
        
        # 保存改造版本
        revised_version = RevisedVersion(
            user_chapter_id=user_chapter_id,
            revised_content=formatted_content,
            style_reference=novel_name or "综合风格",
            revision_notes="AI智能改造" + (f"（基于大纲：{outline.novel_title}）" if outline_id and outline else ""),
            version_number=new_version_number
        )
        db.add(revised_version)
        db.commit()
        db.refresh(revised_version)
        
        return {
            "message": "改造成功",
            "version_id": revised_version.version_id,
            "revised_content": formatted_content,
            "style_reference": revised_version.style_reference,
            "version_number": revised_version.version_number
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"改造失败: {str(e)}")


@router.get("/list")
async def get_user_chapters(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户章节列表"""
    chapters = db.query(UserChapter).filter(
        UserChapter.user_id == current_user.user_id
    ).order_by(UserChapter.created_at.desc()).all()
    
    result = []
    for chapter in chapters:
        version_count = db.query(RevisedVersion).filter(
            RevisedVersion.user_chapter_id == chapter.user_chapter_id
        ).count()
        
        result.append({
            "user_chapter_id": chapter.user_chapter_id,
            "chapter_title": chapter.chapter_title,
            "created_at": chapter.created_at,
            "version_count": version_count,
            "content_preview": chapter.original_content[:100] + "..."
        })
    
    return result


@router.get("/{user_chapter_id}")
async def get_user_chapter_detail(
    user_chapter_id: int,
    db: Session = Depends(get_db)
):
    """获取用户章节详情"""
    chapter = db.query(UserChapter).filter(
        UserChapter.user_chapter_id == user_chapter_id
    ).first()
    
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    # 获取所有改造版本
    versions = db.query(RevisedVersion).filter(
        RevisedVersion.user_chapter_id == user_chapter_id
    ).order_by(RevisedVersion.created_at.desc()).all()
    
    return {
        "user_chapter_id": chapter.user_chapter_id,
        "chapter_title": chapter.chapter_title,
        "original_content": chapter.original_content,
        "created_at": chapter.created_at,
        "versions": [{
            "version_id": v.version_id,
            "revised_content": v.revised_content,
            "style_reference": v.style_reference,
            "revision_notes": v.revision_notes,
            "created_at": v.created_at,
            "is_published": v.is_published
        } for v in versions]
    }


@router.put("/version/{version_id}/content")
async def update_version_content(
    version_id: int,
    content: str = Body(..., embed=True),
    db: Session = Depends(get_db)
):
    """更新改造版本的内容"""
    version = db.query(RevisedVersion).filter(
        RevisedVersion.version_id == version_id
    ).first()
    
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    # 更新内容
    version.revised_content = content
    db.commit()
    
    return {
        "message": "保存成功",
        "version_id": version_id,
        "content_length": len(content)
    }


@router.post("/version/{version_id}/publish")
async def publish_version(
    version_id: int,
    platform_url: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """发布改造版本"""
    from models import PublishRecord
    
    version = db.query(RevisedVersion).filter(
        RevisedVersion.version_id == version_id
    ).first()
    
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    # 标记为已发布
    version.is_published = True
    
    # 创建发布记录
    user_chapter = db.query(UserChapter).filter(
        UserChapter.user_chapter_id == version.user_chapter_id
    ).first()
    
    publish_record = PublishRecord(
        user_id=user_chapter.user_id,
        version_id=version_id,
        platform_url=platform_url
    )
    db.add(publish_record)
    db.commit()
    
    return {
        "message": "发布成功",
        "publish_id": publish_record.publish_id,
        "published_at": publish_record.published_at
    }

