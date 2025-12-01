"""
小说大纲相关API
"""
from fastapi import APIRouter, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from typing import Optional
import json
from datetime import datetime

from database import get_db
from models import NovelOutline, User
from services.ai_service import ai_service, get_user_ai_service
from utils.auth import get_current_user

router = APIRouter()


@router.post("/api/outline/create")
async def create_outline(
    novel_title: str = Form(...),
    original_outline: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建小说大纲"""
    try:
        # 创建大纲记录
        outline = NovelOutline(
            user_id=current_user.user_id,
            novel_title=novel_title,
            original_outline=original_outline
        )
        
        db.add(outline)
        db.commit()
        db.refresh(outline)
        
        return {
            "message": "大纲创建成功",
            "outline_id": outline.outline_id,
            "novel_title": outline.novel_title
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")


@router.post("/api/outline/{outline_id}/optimize")
async def optimize_outline(
    outline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """使用AI优化大纲"""
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    try:
        # 查找大纲
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if not outline:
            raise HTTPException(status_code=404, detail="大纲不存在")
        
        # 调用AI优化
        optimization_result = await user_ai_service.optimize_novel_outline(
            outline.original_outline,
            outline.novel_title
        )
        
        # 更新大纲
        outline.optimized_outline = optimization_result.get("optimized_outline")
        outline.world_setting = optimization_result.get("world_setting")
        outline.power_system = optimization_result.get("power_system")
        outline.character_profiles = optimization_result.get("character_profiles")
        outline.plot_structure = optimization_result.get("plot_structure")
        outline.updated_at = datetime.now()
        
        db.commit()
        db.refresh(outline)
        
        return {
            "message": "大纲优化成功",
            "outline_id": outline.outline_id,
            "optimized_outline": outline.optimized_outline,
            "world_setting": outline.world_setting,
            "power_system": outline.power_system,
            "character_profiles": outline.character_profiles,
            "plot_structure": outline.plot_structure
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.get("/api/outline/list")
async def list_outlines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的所有大纲"""
    try:
        outlines = db.query(NovelOutline).filter(
            NovelOutline.user_id == current_user.user_id
        ).order_by(NovelOutline.updated_at.desc()).all()
        
        return {
            "outlines": [
                {
                    "outline_id": o.outline_id,
                    "novel_title": o.novel_title,
                    "has_optimization": o.optimized_outline is not None,
                    "created_at": o.created_at.isoformat(),
                    "updated_at": o.updated_at.isoformat()
                }
                for o in outlines
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取列表失败: {str(e)}")


@router.get("/api/outline/{outline_id}")
async def get_outline_detail(
    outline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取大纲详情"""
    try:
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if not outline:
            raise HTTPException(status_code=404, detail="大纲不存在")
        
        return {
            "outline_id": outline.outline_id,
            "novel_title": outline.novel_title,
            "original_outline": outline.original_outline,
            "optimized_outline": outline.optimized_outline,
            "world_setting": outline.world_setting,
            "power_system": outline.power_system,
            "character_profiles": outline.character_profiles,
            "plot_structure": outline.plot_structure,
            "created_at": outline.created_at.isoformat(),
            "updated_at": outline.updated_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


@router.put("/api/outline/{outline_id}")
async def update_outline(
    outline_id: int,
    original_outline: Optional[str] = Form(default=None),
    optimized_outline: Optional[str] = Form(default=None),
    world_setting: Optional[str] = Form(default=None),
    power_system: Optional[str] = Form(default=None),
    character_profiles: Optional[str] = Form(default=None),
    plot_structure: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新大纲（可更新任意字段）"""
    try:
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if not outline:
            raise HTTPException(status_code=404, detail="大纲不存在")
        
        # 更新提供的字段
        if original_outline is not None:
            outline.original_outline = original_outline
        if optimized_outline is not None:
            outline.optimized_outline = optimized_outline
        
        # 更新JSON字段（需要解析）
        if world_setting is not None:
            try:
                outline.world_setting = json.loads(world_setting) if isinstance(world_setting, str) else world_setting
            except:
                pass
        
        if power_system is not None:
            try:
                outline.power_system = json.loads(power_system) if isinstance(power_system, str) else power_system
            except:
                pass
        
        if character_profiles is not None:
            try:
                outline.character_profiles = json.loads(character_profiles) if isinstance(character_profiles, str) else character_profiles
            except:
                pass
        
        if plot_structure is not None:
            try:
                outline.plot_structure = json.loads(plot_structure) if isinstance(plot_structure, str) else plot_structure
            except:
                pass
        
        outline.updated_at = datetime.now()
        db.commit()
        db.refresh(outline)
        
        return {
            "message": "大纲更新成功",
            "outline_id": outline.outline_id,
            "optimized_outline": outline.optimized_outline,
            "world_setting": outline.world_setting,
            "power_system": outline.power_system,
            "character_profiles": outline.character_profiles,
            "plot_structure": outline.plot_structure
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.post("/api/outline/{outline_id}/optimize-section")
async def optimize_section(
    outline_id: int,
    section_name: str = Form(...),
    user_requirements: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """优化大纲的特定部分"""
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    try:
        # 查找大纲
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if not outline:
            raise HTTPException(status_code=404, detail="大纲不存在")
        
        # 获取当前内容
        section_content = ""
        if section_name == "optimized_outline":
            section_content = outline.optimized_outline or outline.original_outline
        elif section_name == "world_setting":
            section_content = json.dumps(outline.world_setting, ensure_ascii=False) if outline.world_setting else "{}"
        elif section_name == "power_system":
            section_content = json.dumps(outline.power_system, ensure_ascii=False) if outline.power_system else "{}"
        elif section_name == "character_profiles":
            section_content = json.dumps(outline.character_profiles, ensure_ascii=False) if outline.character_profiles else "{}"
        elif section_name == "plot_structure":
            section_content = json.dumps(outline.plot_structure, ensure_ascii=False) if outline.plot_structure else "{}"
        else:
            raise HTTPException(status_code=400, detail="不支持的部分")
        
        # 调用AI优化
        optimized_content = await user_ai_service.optimize_section(
            section_name=section_name,
            section_content=section_content,
            novel_title=outline.novel_title,
            user_requirements=user_requirements
        )
        
        # 更新对应字段
        if section_name == "optimized_outline":
            outline.optimized_outline = optimized_content
        elif section_name == "world_setting":
            outline.world_setting = optimized_content
        elif section_name == "power_system":
            outline.power_system = optimized_content
        elif section_name == "character_profiles":
            outline.character_profiles = optimized_content
        elif section_name == "plot_structure":
            outline.plot_structure = optimized_content
        
        outline.updated_at = datetime.now()
        db.commit()
        db.refresh(outline)
        
        return {
            "message": f"{section_name}优化成功",
            "section_name": section_name,
            "optimized_content": optimized_content
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.delete("/api/outline/{outline_id}")
async def delete_outline(
    outline_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除大纲"""
    try:
        outline = db.query(NovelOutline).filter(
            NovelOutline.outline_id == outline_id
        ).first()
        
        if not outline:
            raise HTTPException(status_code=404, detail="大纲不存在")
        
        db.delete(outline)
        db.commit()
        
        return {"message": "大纲删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

