"""
用户认证和配置管理API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import timedelta
from cryptography.fernet import Fernet
import base64

from database import get_db
from models import User, UserAIConfig
from utils.auth import (
    hash_password, 
    verify_password, 
    create_access_token, 
    get_current_user,
    authenticate_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

router = APIRouter(prefix="/api", tags=["用户认证和配置"])

# 用于加密API Key的密钥（生产环境应该从环境变量读取）
ENCRYPTION_KEY = Fernet.generate_key()
cipher_suite = Fernet(ENCRYPTION_KEY)


# ==================== Pydantic模型 ====================

class UserRegister(BaseModel):
    """用户注册请求"""
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str
    password: str


class Token(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str


class UserInfo(BaseModel):
    """用户信息响应"""
    user_id: int
    username: str
    email: str
    is_active: bool
    created_at: str
    
    class Config:
        from_attributes = True


class AIConfigCreate(BaseModel):
    """创建AI配置请求"""
    provider: str  # 'openai', 'dashscope', 'wenxin'
    api_key: str
    model_name: str
    api_base_url: Optional[str] = None
    config_name: Optional[str] = None


class AIConfigUpdate(BaseModel):
    """更新AI配置请求"""
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    api_base_url: Optional[str] = None
    config_name: Optional[str] = None


class AIConfigResponse(BaseModel):
    """AI配置响应"""
    config_id: int
    provider: str
    model_name: str
    api_base_url: Optional[str]
    config_name: Optional[str]
    is_active: bool
    created_at: str
    updated_at: str
    api_key_masked: str  # 脱敏的API Key
    
    class Config:
        from_attributes = True


# ==================== 加密解密工具 ====================

def encrypt_api_key(api_key: str) -> str:
    """加密API Key"""
    return cipher_suite.encrypt(api_key.encode()).decode()


def decrypt_api_key(encrypted_key: str) -> str:
    """解密API Key"""
    return cipher_suite.decrypt(encrypted_key.encode()).decode()


def mask_api_key(api_key: str) -> str:
    """脱敏显示API Key"""
    if len(api_key) <= 8:
        return "****"
    return api_key[:4] + "****" + api_key[-4:]


# ==================== 用户认证接口 ====================

@router.post("/auth/register", response_model=UserInfo)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """
    用户注册
    """
    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已被注册"
        )
    
    # 检查邮箱是否已存在
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已被注册"
        )
    
    # 创建新用户
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        is_active=True
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserInfo(
        user_id=new_user.user_id,
        username=new_user.username,
        email=new_user.email,
        is_active=new_user.is_active,
        created_at=new_user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    )


@router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录
    """
    user = authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 创建访问令牌
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.user_id)},  # 将user_id转换为字符串
        expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")


@router.get("/user/me", response_model=UserInfo)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    获取当前用户信息
    """
    return UserInfo(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        is_active=current_user.is_active,
        created_at=current_user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    )


# ==================== AI配置管理接口 ====================

@router.get("/user/ai-configs", response_model=List[AIConfigResponse])
async def get_ai_configs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的所有AI配置
    """
    configs = db.query(UserAIConfig).filter(
        UserAIConfig.user_id == current_user.user_id
    ).all()
    
    result = []
    for config in configs:
        # 解密API Key并脱敏显示
        try:
            decrypted_key = decrypt_api_key(config.api_key)
            masked_key = mask_api_key(decrypted_key)
        except:
            masked_key = "****"
        
        result.append(AIConfigResponse(
            config_id=config.config_id,
            provider=config.provider,
            model_name=config.model_name,
            api_base_url=config.api_base_url,
            config_name=config.config_name,
            is_active=config.is_active,
            created_at=config.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            updated_at=config.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
            api_key_masked=masked_key
        ))
    
    return result


@router.post("/user/ai-configs", response_model=AIConfigResponse)
async def create_ai_config(
    config_data: AIConfigCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建新的AI配置
    """
    # 验证provider
    valid_providers = ['openai', 'dashscope', 'wenxin']
    if config_data.provider not in valid_providers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的provider，请使用: {', '.join(valid_providers)}"
        )
    
    # 加密API Key
    encrypted_key = encrypt_api_key(config_data.api_key)
    
    # 创建配置
    new_config = UserAIConfig(
        user_id=current_user.user_id,
        provider=config_data.provider,
        api_key=encrypted_key,
        model_name=config_data.model_name,
        api_base_url=config_data.api_base_url,
        config_name=config_data.config_name or f"{config_data.provider}-{config_data.model_name}",
        is_active=False  # 默认不激活
    )
    
    db.add(new_config)
    db.commit()
    db.refresh(new_config)
    
    return AIConfigResponse(
        config_id=new_config.config_id,
        provider=new_config.provider,
        model_name=new_config.model_name,
        api_base_url=new_config.api_base_url,
        config_name=new_config.config_name,
        is_active=new_config.is_active,
        created_at=new_config.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        updated_at=new_config.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        api_key_masked=mask_api_key(config_data.api_key)
    )


@router.put("/user/ai-configs/{config_id}", response_model=AIConfigResponse)
async def update_ai_config(
    config_id: int,
    config_data: AIConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新AI配置
    """
    # 查找配置
    config = db.query(UserAIConfig).filter(
        UserAIConfig.config_id == config_id,
        UserAIConfig.user_id == current_user.user_id
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 更新字段
    if config_data.api_key:
        config.api_key = encrypt_api_key(config_data.api_key)
    if config_data.model_name:
        config.model_name = config_data.model_name
    if config_data.api_base_url is not None:
        config.api_base_url = config_data.api_base_url
    if config_data.config_name:
        config.config_name = config_data.config_name
    
    db.commit()
    db.refresh(config)
    
    # 解密并脱敏
    decrypted_key = decrypt_api_key(config.api_key)
    
    return AIConfigResponse(
        config_id=config.config_id,
        provider=config.provider,
        model_name=config.model_name,
        api_base_url=config.api_base_url,
        config_name=config.config_name,
        is_active=config.is_active,
        created_at=config.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        updated_at=config.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        api_key_masked=mask_api_key(decrypted_key)
    )


@router.put("/user/ai-configs/{config_id}/activate")
async def activate_ai_config(
    config_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    激活指定的AI配置（同时停用其他配置）
    """
    # 查找配置
    config = db.query(UserAIConfig).filter(
        UserAIConfig.config_id == config_id,
        UserAIConfig.user_id == current_user.user_id
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    # 停用该用户的所有配置
    db.query(UserAIConfig).filter(
        UserAIConfig.user_id == current_user.user_id
    ).update({"is_active": False})
    
    # 激活当前配置
    config.is_active = True
    db.commit()
    
    return {"message": "配置已激活", "config_id": config_id}


@router.delete("/user/ai-configs/{config_id}")
async def delete_ai_config(
    config_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除AI配置
    """
    # 查找配置
    config = db.query(UserAIConfig).filter(
        UserAIConfig.config_id == config_id,
        UserAIConfig.user_id == current_user.user_id
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="配置不存在"
        )
    
    db.delete(config)
    db.commit()
    
    return {"message": "配置已删除"}


@router.post("/user/ai-configs/test")
async def test_ai_config(
    config_data: AIConfigCreate,
    current_user: User = Depends(get_current_user)
):
    """
    测试AI配置是否有效
    """
    try:
        # 根据provider测试连接
        if config_data.provider == 'dashscope':
            import dashscope
            dashscope.api_key = config_data.api_key
            from dashscope import Generation
            
            response = Generation.call(
                model=config_data.model_name,
                prompt="测试连接",
                max_tokens=10
            )
            
            if response.status_code == 200:
                return {"success": True, "message": "配置有效"}
            else:
                return {"success": False, "message": f"测试失败: {response.message}"}
                
        elif config_data.provider == 'openai':
            from openai import OpenAI
            
            client = OpenAI(
                api_key=config_data.api_key,
                base_url=config_data.api_base_url
            )
            
            # 简单测试
            response = client.chat.completions.create(
                model=config_data.model_name,
                messages=[{"role": "user", "content": "测试"}],
                max_tokens=10
            )
            
            return {"success": True, "message": "配置有效"}
        
        else:
            return {"success": False, "message": "暂不支持该provider的测试"}
            
    except Exception as e:
        return {"success": False, "message": f"测试失败: {str(e)}"}

