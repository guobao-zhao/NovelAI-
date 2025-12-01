"""
聊天API路由
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import json
import os

from database import get_db
from models import ChatMessage, User
from services.ai_service import ai_service, get_user_ai_service
from utils.auth import get_current_user

router = APIRouter(prefix="/api/chat", tags=["聊天"])


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str
    user_id: Optional[int] = None
    model: Optional[str] = None  # 指定使用的模型


class MessageResponse(BaseModel):
    """消息响应"""
    message_id: int
    role: str
    content: str
    created_at: datetime


@router.get("/models")
async def get_available_models(
    current_user: User = Depends(get_current_user)
):
    """
    获取可用的模型列表
    """
    try:
        # 读取模型配置文件
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "model_config.json")
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")


@router.post("/send")
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发送聊天消息并获取流式响应
    """
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    try:
        # 获取使用的模型
        model = request.model or "qwen3-max-preview"
        # 1. 保存用户消息到数据库
        user_message = ChatMessage(
            user_id=current_user.user_id,
            role="user",
            content=request.message
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # 2. 获取历史消息（最近10条）
        history_messages = db.query(ChatMessage).order_by(
            ChatMessage.created_at.desc()
        ).limit(10).all()
        
        # 反转顺序，使其按时间正序排列
        history_messages.reverse()
        
        # 3. 构建消息列表
        messages = []
        # 添加系统提示
        messages.append({
            "role": "system",
            "content": "你是一位专业的小说创作助手，擅长帮助作者解决写作中的各种问题，包括情节设计、人物塑造、世界观构建等。"
        })
        
        # 添加历史消息
        for msg in history_messages:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })
        
        # 4. 定义流式响应生成器
        async def generate_response():
            full_response = ""
            
            try:
                # 流式获取AI响应（传入指定的模型）
                async for chunk in user_ai_service.chat_stream(messages, model=model):
                    full_response += chunk
                    # 返回数据给前端（SSE格式）
                    # 每个 chunk 单独发送，确保立即传输
                    yield f"data: {chunk}\n\n"
                
                # 5. 保存AI响应到数据库
                assistant_message = ChatMessage(
                    user_id=current_user.user_id,
                    role="assistant",
                    content=full_response
                )
                db.add(assistant_message)
                db.commit()
                
                # 发送结束标记
                yield "data: [DONE]\n\n"
            except Exception as e:
                print(f"流式响应错误: {e}")
                yield f"data: 错误: {str(e)}\n\n"
                yield "data: [DONE]\n\n"
        
        # 返回流式响应
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"聊天失败: {str(e)}")


@router.get("/history")
async def get_chat_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取聊天历史记录
    """
    try:
        query = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.user_id)
        
        messages = query.order_by(
            ChatMessage.created_at.desc()
        ).limit(limit).all()
        
        # 反转顺序，使其按时间正序排列
        messages.reverse()
        
        return {
            "messages": [
                {
                    "message_id": msg.message_id,
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史记录失败: {str(e)}")


@router.delete("/history")
async def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    清空聊天历史记录
    """
    try:
        query = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.user_id)
        
        deleted_count = query.delete()
        db.commit()
        
        return {
            "message": "聊天历史已清空",
            "deleted_count": deleted_count
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"清空历史记录失败: {str(e)}")
