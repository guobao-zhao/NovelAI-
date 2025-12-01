"""
AI服务 - 调用大模型进行分析和改造
"""
from typing import Dict, Optional, List, AsyncGenerator
import json
import os
try:
    import openai
    from openai import OpenAI
except ImportError:
    openai = None
    OpenAI = None

try:
    import dashscope
    from dashscope import Generation
except ImportError:
    dashscope = None

from config import settings


class AIService:
    """AI服务类（支持用户配置隔离）"""
    
    def __init__(self, user_config: Optional[Dict] = None):
        """
        初始化AI服务
        
        Args:
            user_config: 用户配置字典，包含：
                - provider: 'openai', 'dashscope', 'wenxin'
                - api_key: API密钥
                - model_name: 模型名称
                - api_base_url: 可选，自定义API地址
        """
        self.use_dashscope = False
        self.use_openai = False
        self.chat_client = None  # 聊天专用客户端
        self.model = None
        self.provider = None
        
        # 如果提供了用户配置，使用用户配置
        if user_config:
            self._init_from_user_config(user_config)
        else:
            # 否则使用系统默认配置（向后兼容）
            self._init_from_system_config()
    
    def _init_from_user_config(self, config: Dict):
        """从用户配置初始化"""
        self.provider = config.get('provider')
        api_key = config.get('api_key')
        model_name = config.get('model_name')
        api_base_url = config.get('api_base_url')
        
        if self.provider == 'dashscope':
            if dashscope is None:
                raise Exception("未安装dashscope库，请运行: pip install dashscope")
            
            dashscope.api_key = api_key
            self.use_dashscope = True
            self.model = model_name
            print(f"✅ 使用用户配置：阿里百炼 - {model_name}")
            
            # 初始化聊天专用客户端
            if OpenAI:
                self.chat_client = OpenAI(
                    api_key=api_key,
                    base_url=api_base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1",
                )
        
        elif self.provider == 'openai':
            if openai is None:
                raise Exception("未安装openai库")
            
            self.use_openai = True
            self.model = model_name
            print(f"✅ 使用用户配置：OpenAI - {model_name}")
            
            # 初始化客户端
            if OpenAI:
                self.chat_client = OpenAI(
                    api_key=api_key,
                    base_url=api_base_url
                )
        
        else:
            raise Exception(f"不支持的provider: {self.provider}")
    
    def _init_from_system_config(self):
        """从系统配置初始化（向后兼容）"""
        # 优先使用阿里百炼
        if settings.DASHSCOPE_API_KEY:
            if dashscope is None:
                print("警告：未安装dashscope库，请运行: pip install dashscope")
            else:
                dashscope.api_key = settings.DASHSCOPE_API_KEY
                self.use_dashscope = True
                self.provider = 'dashscope'
                self.model = 'deepseek-r1'
                print("✅ 使用系统配置：阿里百炼（DashScope）")
                
                # 初始化聊天专用客户端（使用 OpenAI 兼容模式）
                if OpenAI:
                    self.chat_client = OpenAI(
                        api_key=settings.DASHSCOPE_API_KEY,
                        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
                    )
                    print("✅ 聊天服务使用 qwen3-max-preview 模型")
        
        # 备选OpenAI
        elif settings.OPENAI_API_KEY:
            if openai is None:
                print("警告：未安装openai库")
            else:
                openai.api_key = settings.OPENAI_API_KEY
                self.model = settings.OPENAI_MODEL
                self.use_openai = True
                self.provider = 'openai'
                print("✅ 使用系统配置：OpenAI")
    
    async def analyze_classic_chapter(self, content: str) -> Dict:
        """
        分析经典小说章节
        
        Args:
            content: 章节内容
            
        Returns:
            分析结果字典，包含：writing_style, techniques, character_portrayal, plot_design
        """
        prompt = f"""你是一位资深的文学评论家和写作导师。请深入分析以下小说章节：

【章节内容】
{content[:5000]}...  

请从以下维度进行专业分析，并以JSON格式返回结果：

1. **写作风格** (writing_style)：
   - 叙事视角和节奏
   - 语言特色（简洁/华丽/朴实等）
   - 修辞手法运用
   
2. **写作技巧** (techniques)：
   - 场景描写技巧
   - 对话设计特点
   - 情感渲染方法
   
3. **人物刻画** (character_portrayal)：
   - 人物性格塑造方法
   - 心理活动描写
   - 人物行为的合理性
   
4. **剧情设定** (plot_design)：
   - 冲突设置方式
   - 情节推进节奏
   - 伏笔和悬念布局

请严格按照以下JSON格式返回：
{{
    "writing_style": {{
        "narrative_perspective": "...",
        "language_style": "...",
        "rhetoric": "..."
    }},
    "techniques": {{
        "scene_description": "...",
        "dialogue_design": "...",
        "emotional_rendering": "..."
    }},
    "character_portrayal": {{
        "personality_shaping": "...",
        "psychological_description": "...",
        "behavior_logic": "..."
    }},
    "plot_design": {{
        "conflict_setting": "...",
        "plot_pacing": "...",
        "foreshadowing": "..."
    }}
}}"""
        
        try:
            if self.use_dashscope:
                response = await self._call_dashscope(prompt, json_mode=True)
            elif self.use_openai:
                response = await self._call_openai(prompt, json_mode=True)
            else:
                # 如果没有配置API，返回示例数据
                response = self._get_example_analysis()
            
            return response
        except Exception as e:
            print(f"AI分析出错: {str(e)}")
            return self._get_example_analysis()
    
    async def revise_user_chapter(
        self, 
        user_content: str, 
        style_knowledge: str,
        novel_name: Optional[str] = None
    ) -> str:
        """
        改造用户章节
        
        Args:
            user_content: 用户原创章节内容
            style_knowledge: 经典风格知识
            novel_name: 参考的经典小说名称
            
        Returns:
            改造后的章节内容
        """
        prompt = f"""你是一位顶尖的小说作家，已经深入学习了经典小说的写作精髓。

【经典风格参考{f'（{novel_name}）' if novel_name else ''}】
{style_knowledge}

现在，请帮助改进以下用户创作的章节：

【用户原创章节】
{user_content}

**改造要求**：
1. 严格保留原有剧情主线和核心创意
2. 参考经典风格，提升文笔质量
3. 增强场景描写的画面感和氛围感
4. 优化人物对话的自然度和个性化
5. 深化人物心理和情感描写
6. 提升情节的张力和吸引力
7. 保持原作者的创作意图和故事走向
8. 丰富剧情细节，不要让情节过于简单，增加矛盾冲突，增强剧情张力
9. 人物刻画饱满，不要让角色过于扁平，要有丰富的内心世界和行为逻辑

请直接输出改造后的完整章节内容，不要添加任何说明或评论。"""
        
        try:
            if self.use_dashscope:
                revised_content = await self._call_dashscope(prompt, json_mode=False)
            elif self.use_openai:
                revised_content = await self._call_openai(prompt, json_mode=False)
            else:
                # 如果没有配置API，返回带改进标记的原文
                revised_content = self._get_example_revision(user_content)
            
            return revised_content
        except Exception as e:
            print(f"AI改造出错: {str(e)}")
            return f"【AI改造失败，返回原文】\n\n{user_content}"
    
    async def _call_dashscope(self, prompt: str, json_mode: bool = True) -> any:
        """调用阿里百炼（DashScope）API"""
        try:
            # 使用同步调用（因为dashscope库不支持异步）
            import asyncio
            
            def _sync_call():
                response = Generation.call(
                    model=self.model or 'deepseek-r1',  # 使用配置的模型
                    prompt=prompt,
                    result_format='message'
                )
                
                if response.status_code == 200:
                    content = response.output.choices[0].message.content
                    
                    if json_mode:
                        # 尝试提取JSON
                        try:
                            # 可能返回的是markdown格式的json
                            if '```json' in content:
                                json_start = content.find('```json') + 7
                                json_end = content.find('```', json_start)
                                content = content[json_start:json_end].strip()
                            elif '```' in content:
                                json_start = content.find('```') + 3
                                json_end = content.find('```', json_start)
                                content = content[json_start:json_end].strip()
                            
                            return json.loads(content)
                        except:
                            # 如果无法解析，返回示例
                            return None
                    else:
                        return content
                else:
                    print(f"DashScope API错误: {response.code} - {response.message}")
                    return None
            
            # 在线程池中执行同步调用
            result = await asyncio.get_event_loop().run_in_executor(None, _sync_call)
            if result is None:
                raise Exception("DashScope返回结果为空")
            return result
            
        except Exception as e:
            raise Exception(f"DashScope API调用失败: {str(e)}")
    
    async def _call_openai(self, prompt: str, json_mode: bool = True) -> any:
        """调用OpenAI API"""
        try:
            if json_mode:
                response = await openai.ChatCompletion.acreate(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是一位专业的文学分析专家。"},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"}
                )
            else:
                response = await openai.ChatCompletion.acreate(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是一位顶尖的小说作家。"},
                        {"role": "user", "content": prompt}
                    ]
                )
            
            content = response.choices[0].message.content
            
            if json_mode:
                import json
                return json.loads(content)
            else:
                return content
        except Exception as e:
            raise Exception(f"OpenAI API调用失败: {str(e)}")
    
    def _get_example_analysis(self) -> Dict:
        """获取示例分析结果（用于测试）"""
        return {
            "writing_style": {
                "narrative_perspective": "第三人称全知视角，叙事节奏张弛有度",
                "language_style": "文字简洁有力，富有画面感",
                "rhetoric": "大量运用比喻、拟人等修辞手法"
            },
            "techniques": {
                "scene_description": "善于通过环境描写烘托氛围",
                "dialogue_design": "对话简练传神，符合人物性格",
                "emotional_rendering": "通过细节描写展现人物情感"
            },
            "character_portrayal": {
                "personality_shaping": "通过行为和对话展现性格特点",
                "psychological_description": "细腻刻画人物内心活动",
                "behavior_logic": "人物行为符合性格和背景设定"
            },
            "plot_design": {
                "conflict_setting": "层层递进的冲突设置",
                "plot_pacing": "快慢有致，张弛结合",
                "foreshadowing": "巧妙埋下伏笔，引人入胜"
            }
        }
    
    def _get_example_revision(self, original: str) -> str:
        """获取示例改造结果（用于测试）"""
        return f"""【AI改造示例 - 请配置API密钥以使用真实AI功能】

{original}

【改进说明】
- 优化了语言表达
- 增强了场景描写
- 深化了人物刻画
- 提升了情节张力"""
    
    def format_chapter_content(self, content: str) -> str:
        """
        格式化章节内容，添加段落首行缩进
        
        Args:
            content: 原始内容
            
        Returns:
            格式化后的内容
        """
        # 按换行符分割段落
        paragraphs = content.split('\n')
        
        # 为每个非空段落添加首行缩进（两个全角空格）
        formatted_paragraphs = []
        for para in paragraphs:
            para = para.strip()
            if para:
                # 添加两个全角空格作为首行缩进
                formatted_paragraphs.append('　　' + para)
            else:
                # 保留空行
                formatted_paragraphs.append('')
        
        return '\n'.join(formatted_paragraphs)
    
    async def optimize_novel_outline(self, outline: str, novel_title: str) -> Dict:
        """
        优化小说大纲
        
        Args:
            outline: 原始大纲
            novel_title: 小说标题
            
        Returns:
            优化结果字典，包含：optimized_outline, world_setting, power_system, character_profiles, plot_structure
        """
        prompt = f"""你是一位资深的网络小说编辑和创作顾问。请对以下小说大纲进行深度优化和扩展：

【小说标题】
{novel_title}

【原始大纲】
{outline}

请从以下维度进行优化，并参考经典小说的设定方式，使整个世界观更加完整、有深度和逻辑性：

1. **优化后的大纲** (optimized_outline)：
   - 补充细节和转折点
   - 优化情节结构和节奏
   - 增强戏剧冲突
   - 完善主线和支线的关联

2. **世界观设定** (world_setting)：
   - 势力门派分布及特点
   - 地理环境和文化背景
   - 历史传承和重要事件
   - 各势力之间的关系网络

3. **实力等级系统** (power_system)：
   - 完整的等级划分（参考经典修真/玄幻体系）
   - 每个等级的特征和能力
   - 升级所需条件和难度
   - 等级之间的实力差距
   - 确保系统有逻辑性，不会出现战力崩坏

4. **主要角色设定** (character_profiles)：
   - 主角的背景、性格、目标、成长路线
   - 重要配角的定位和作用
   - 反派角色的动机和层次
   - 角色之间的关系图谱

5. **情节结构** (plot_structure)：
   - 开篇引入
   - 序章发展阶段
   - 高潮冲突点
   - 结局走向
   - 重要转折点的布局

请严格按照以下JSON格式返回：
{{
    "optimized_outline": "优化后的完整大纲...",
    "world_setting": {{
        "factions": ["势力1说明", "势力2说明", ...],
        "geography": "地理环境描述",
        "culture": "文化背景",
        "history": "历史传承",
        "relationships": "势力关系网络"
    }},
    "power_system": {{
        "levels": [
            {{"name": "等级名", "description": "特征描述", "requirements": "突破条件"}},
            ...
        ],
        "rules": "体系规则说明"
    }},
    "character_profiles": {{
        "protagonist": {{"name": "姓名", "background": "背景", "personality": "性格", "goals": "目标", "growth_path": "成长路线"}},
        "supporting": [{{"name": "...", "role": "...", "relationship": "..."}}, ...],
        "antagonists": [{{"name": "...", "motivation": "...", "depth": "..."}}, ...]
    }},
    "plot_structure": {{
        "opening": "开篇引入",
        "development": ["发展阶段1", "发展阶段2", ...],
        "climax": "高潮冲突点",
        "ending": "结局走向",
        "key_turning_points": ["转折点1", "转折点2", ...]
    }}
}}"""

        if self.use_dashscope:
            return await self._call_dashscope(prompt, json_mode=True)
        elif self.use_openai:
            return await self._call_openai(prompt, json_mode=True)
        else:
            # 返回示例
            return self._get_example_outline_optimization()
    
    def _get_example_outline_optimization(self) -> Dict:
        """获取示例大纲优化结果（用于测试）"""
        return {
            "optimized_outline": "【示例优化大纲 - 请配置API密钥以使用真实AI功能】\n\n这是一个优化后的大纲示例...",
            "world_setting": {
                "factions": ["天剑宗：正道第一大派", "魔道联盟：邪道势力联合体"],
                "geography": "分为东南西北中五大区域",
                "culture": "修仙文化盛行",
                "history": "上古大战后的新时代",
                "relationships": "正邪两道对立"
            },
            "power_system": {
                "levels": [
                    {"name": "练气期", "description": "初级修士", "requirements": "感应灵气"},
                    {"name": "筑基期", "description": "筑基成功", "requirements": "完美练气"}
                ],
                "rules": "等级森严，越级挑战极难"
            },
            "character_profiles": {
                "protagonist": {
                    "name": "主角",
                    "background": "普通少年",
                    "personality": "坚韧不拔",
                    "goals": "成为强者",
                    "growth_path": "从弱到强的逆袭之路"
                },
                "supporting": [],
                "antagonists": []
            },
            "plot_structure": {
                "opening": "主角获得奇遇",
                "development": ["修炼提升", "结识伙伴", "面对强敌"],
                "climax": "最终大战",
                "ending": "成为一代强者",
                "key_turning_points": ["获得传承", "突破瓶颈", "师门被灭"]
            }
        }
    
    async def optimize_section(
        self, 
        section_name: str, 
        section_content: str, 
        novel_title: str,
        user_requirements: Optional[str] = None
    ) -> any:
        """
        优化大纲的某个特定部分
        
        Args:
            section_name: 部分名称 (world_setting/power_system/character_profiles/plot_structure/optimized_outline)
            section_content: 当前内容
            novel_title: 小说标题
            user_requirements: 用户的具体要求
            
        Returns:
            优化后的内容（JSON或文本）
        """
        section_guides = {
            "optimized_outline": {
                "title": "优化后大纲",
                "instructions": """请优化以下大纲，要求：
- 补充细节和转折点
- 优化情节结构和节奏
- 增强戏剧冲突
- 完善主线和支线的关联
- 确保逻辑严密，没有矛盾之处

直接输出优化后的完整大纲内容（纯文本，不要JSON格式）。"""
            },
            "world_setting": {
                "title": "世界观设定",
                "instructions": """请优化世界观设定，要求：
- 势力门派分布及特点
- 地理环境和文化背景
- 历史传承和重要事件
- 各势力之间的关系网络
- 确保世界观完整、有深度

请以JSON格式返回：
{
    "factions": ["势力1说明", "势力2说明", ...],
    "geography": "地理环境描述",
    "culture": "文化背景",
    "history": "历史传承",
    "relationships": "势力关系网络"
}"""
            },
            "power_system": {
                "title": "实力等级系统",
                "instructions": """请优化实力等级系统，要求：
- 完整的等级划分（参考经典修真/玄幻体系）
- 每个等级的特征和能力
- 升级所需条件和难度
- 等级之间的实力差距
- 确保系统有逻辑性，不会出现战力崩坏

请以JSON格式返回：
{
    "levels": [
        {"name": "等级名", "description": "特征描述", "requirements": "突破条件"},
        ...
    ],
    "rules": "体系规则说明"
}"""
            },
            "character_profiles": {
                "title": "主要角色设定",
                "instructions": """请优化角色设定，要求：
- 主角的背景、性格、目标、成长路线
- 重要配角的定位和作用
- 反派角色的动机和层次
- 角色之间的关系图谱
- 角色性格立体、有深度

请以JSON格式返回：
{
    "protagonist": {"name": "姓名", "background": "背景", "personality": "性格", "goals": "目标", "growth_path": "成长路线"},
    "supporting": [{"name": "...", "role": "...", "relationship": "..."}, ...],
    "antagonists": [{"name": "...", "motivation": "...", "depth": "..."}, ...]
}"""
            },
            "plot_structure": {
                "title": "情节结构",
                "instructions": """请优化情节结构，要求：
- 开篇引入要吸引人
- 发展阶段要层层递进
- 高潮冲突点要震撼
- 结局走向要合理
- 转折点布局要巧妙

请以JSON格式返回：
{
    "opening": "开篇引入",
    "development": ["发展阶段1", "发展阶段2", ...],
    "climax": "高潮冲突点",
    "ending": "结局走向",
    "key_turning_points": ["转折点1", "转折点2", ...]
}"""
            }
        }
        
        guide = section_guides.get(section_name)
        if not guide:
            raise ValueError(f"不支持的部分: {section_name}")
        
        prompt = f"""你是一位资深的网络小说编辑和创作顾问。

【小说标题】
{novel_title}

【当前{guide['title']}】
{section_content}

{f"【用户要求】\n{user_requirements}\n" if user_requirements else ""}

{guide['instructions']}"""
        
        try:
            is_json = section_name != "optimized_outline"
            
            if self.use_dashscope:
                result = await self._call_dashscope(prompt, json_mode=is_json)
            elif self.use_openai:
                result = await self._call_openai(prompt, json_mode=is_json)
            else:
                # 返回示例
                if is_json:
                    result = {"message": "【示例优化 - 请配置API密钥】"}
                else:
                    result = "【示例优化 - 请配置API密钥】\n\n" + section_content
            
            return result
        except Exception as e:
            print(f"AI优化部分出错: {str(e)}")
            raise Exception(f"AI优化失败: {str(e)}")
    
    async def chat_stream(
        self, 
        messages: List[Dict[str, str]],
        model: str = "qwen3-max-preview"
    ) -> AsyncGenerator[str, None]:
        """
        聊天流式返回
        
        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}, ...]
            model: 使用的模型名称
            
        Yields:
            流式返回的文本片段
        """
        if not self.chat_client:
            yield "错误：聊天服务未初始化，请检查 DASHSCOPE_API_KEY 配置"
            return
        
        try:
            # 使用指定的模型进行聊天
            print(f"使用模型: {model}")
            completion = self.chat_client.chat.completions.create(
                model=model,
                messages=messages,
                stream=True
            )
            
            # 流式返回结果
            import asyncio
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    yield content
                    # 让出控制权，确保数据立即发送
                    await asyncio.sleep(0)
                    
        except Exception as e:
            error_msg = f"聊天服务错误: {str(e)}"
            print(error_msg)
            yield error_msg
    
    async def synthesize_writing_guidelines(
        self,
        novel_name: str,
        author: str,
        chapter_analyses: List[Dict]
    ) -> Dict:
        """
        汇总多个章节的分析结果，提炼写作纲领
        
        Args:
            novel_name: 小说名称
            author: 作者
            chapter_analyses: 各章节的分析结果列表
            
        Returns:
            汇总的写作纲领字典
        """
        # 构建提示词
        analyses_text = ""
        for i, analysis in enumerate(chapter_analyses, 1):
            analyses_text += f"\n\n### 章节{i}分析:\n"
            analyses_text += f"写作风格: {json.dumps(analysis.get('writing_style', {}), ensure_ascii=False)}\n"
            analyses_text += f"写作技巧: {json.dumps(analysis.get('techniques', {}), ensure_ascii=False)}\n"
            analyses_text += f"人物刻画: {json.dumps(analysis.get('character_portrayal', {}), ensure_ascii=False)}\n"
            analyses_text += f"剧情设定: {json.dumps(analysis.get('plot_design', {}), ensure_ascii=False)}\n"
        
        prompt = f"""你是一位资深的文学评论家和写作导师。请分析《{novel_name}》（作者：{author}）的多个章节分析结果，提炼出统一的写作纲领和技巧指南。

{analyses_text}

请从以下维度进行汇总提炼，形成一套可复用的写作指南：

1. **核心写作风格** (core_style)：
   - 总结该作品的整体叙事风格
   - 提炼语言特色的共性
   - 归纳修辞手法的运用规律

2. **关键写作技巧** (key_techniques)：
   - 场景描写的核心方法
   - 对话设计的要点
   - 情感渲染的技巧

3. **人物刻画要领** (character_methods)：
   - 人物塑造的核心手法
   - 心理描写的技巧
   - 行为逻辑的构建方式

4. **剧情设计原则** (plot_principles)：
   - 冲突设置的方法论
   - 节奏控制的要点
   - 伏笔布局的技巧

5. **实用写作建议** (practical_tips)：
   - 开篇技巧
   - 承转技巧
   - 结尾技巧
   - 常见问题与解决方案

请严格按照以下JSON格式返回：
{{
    "core_style": {{
        "narrative_style": "...",
        "language_features": "...",
        "rhetoric_patterns": "..."
    }},
    "key_techniques": {{
        "scene_writing": "...",
        "dialogue_design": "...",
        "emotion_rendering": "..."
    }},
    "character_methods": {{
        "personality_shaping": "...",
        "psychology_description": "...",
        "behavior_logic": "..."
    }},
    "plot_principles": {{
        "conflict_setting": "...",
        "pacing_control": "...",
        "foreshadowing": "..."
    }},
    "practical_tips": {{
        "opening": "...",
        "transition": "...",
        "ending": "...",
        "common_issues": "..."
    }}
}}"""
        
        try:
            if self.use_dashscope:
                result = await self._call_dashscope(prompt, json_mode=True)
            elif self.use_openai:
                result = await self._call_openai(prompt, json_mode=True)
            else:
                result = self._get_example_guidelines()
            
            return result
        except Exception as e:
            print(f"AI汇总写作纲领出错: {str(e)}")
            return self._get_example_guidelines()
    
    async def merge_chapter_to_guidelines(
        self,
        novel_name: str,
        author: str,
        existing_guidelines: Dict,
        new_chapter_analysis: Dict
    ) -> Dict:
        """
        智能合并新章节分析到现有写作纲领（去重、提炼）
        
        Args:
            novel_name: 小说名称
            author: 作者
            existing_guidelines: 现有的写作纲领
            new_chapter_analysis: 新章节的分析结果
            
        Returns:
            更新后的写作纲领
        """
        existing_text = json.dumps(existing_guidelines, ensure_ascii=False, indent=2) if existing_guidelines else "暂无"
        new_analysis_text = json.dumps(new_chapter_analysis, ensure_ascii=False, indent=2)
        
        prompt = f"""你是一位资深的文学评论家和写作导师。现在需要将《{novel_name}》（作者：{author}）的新章节分析结果，智能合并到现有的写作纲领中。

**现有写作纲领：**
```json
{existing_text}
```

**新章节分析结果：**
```json
{new_analysis_text}
```

**任务要求：**
1. **去重**：如果新章节的特征与现有纲领重复或相似，不要重复添加
2. **提炼**：提取新章节中独特的、有价值的写作技巧和特征
3. **融合**：将新特征自然地融入现有纲领，保持结构完整
4. **精炼**：保持纲领简洁实用，避免冗余描述
5. **增强**：如果新章节提供了更好的表述或更深刻的见解，可以替换或增强现有内容

请严格按照以下JSON格式返回更新后的完整纲领：
{{
    "core_style": {{
        "narrative_style": "...",
        "language_features": "...",
        "rhetoric_patterns": "..."
    }},
    "key_techniques": {{
        "scene_writing": "...",
        "dialogue_design": "...",
        "emotion_rendering": "..."
    }},
    "character_methods": {{
        "personality_shaping": "...",
        "psychology_description": "...",
        "behavior_logic": "..."
    }},
    "plot_principles": {{
        "conflict_setting": "...",
        "pacing_control": "...",
        "foreshadowing": "..."
    }},
    "practical_tips": {{
        "opening": "...",
        "transition": "...",
        "ending": "...",
        "common_issues": "..."
    }}
}}"""
        
        try:
            if self.use_dashscope:
                result = await self._call_dashscope(prompt, json_mode=True)
            elif self.use_openai:
                result = await self._call_openai(prompt, json_mode=True)
            else:
                result = new_chapter_analysis  # 测试模式
            
            return result
        except Exception as e:
            print(f"AI合并写作纲领出错: {str(e)}")
            # 出错时返回现有纲领
            return existing_guidelines if existing_guidelines else new_chapter_analysis
    
    def _get_example_guidelines(self) -> Dict:
        """获取示例写作纲领（用于测试）"""
        return {
            "core_style": {
                "narrative_style": "第三人称全知视角，节奏张弛有度",
                "language_features": "文字简洁有力，富有画面感",
                "rhetoric_patterns": "善用比喻、拟人等修辞手法"
            },
            "key_techniques": {
                "scene_writing": "通过环境描写烘托氛围，注重细节刻画",
                "dialogue_design": "对话简练传神，符合人物性格",
                "emotion_rendering": "通过细节和动作展现情感变化"
            },
            "character_methods": {
                "personality_shaping": "通过行为和对话展现性格特点",
                "psychology_description": "细腻刻画人物内心活动",
                "behavior_logic": "人物行为符合性格和背景设定"
            },
            "plot_principles": {
                "conflict_setting": "层层递进的冲突设置，矛盾逐步升级",
                "pacing_control": "快慢结合，张弛有致",
                "foreshadowing": "巧妙埋下伏笔，引人入胜"
            },
            "practical_tips": {
                "opening": "制造悬念或冲突，快速吸引读者",
                "transition": "自然过渡，保持节奏感",
                "ending": "留白或反转，让读者回味",
                "common_issues": "避免过度描写，保持故事推进"
            }
        }


# 创建全局AI服务实例（向后兼容，使用系统配置）
ai_service = AIService()


# ==================== 用户专属AI服务工厂 ====================

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session


def get_user_ai_service(user_id: int, db: Session) -> AIService:
    """
    根据用户ID获取其专属的AI服务实例
    
    Args:
        user_id: 用户ID
        db: 数据库会话
        
    Returns:
        AIService实例
        
    Raises:
        HTTPException: 用户未配置AI或配置无效
    """
    from models import UserAIConfig
    from api.user import decrypt_api_key
    
    # 查找用户的活跃配置
    config = db.query(UserAIConfig).filter(
        UserAIConfig.user_id == user_id,
        UserAIConfig.is_active == True
    ).first()
    
    if not config:
        raise HTTPException(
            status_code=400,
            detail="请先在用户中心配置并激活大模型"
        )
    
    # 解密API Key
    try:
        decrypted_key = decrypt_api_key(config.api_key)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"解密API Key失败: {str(e)}"
        )
    
    # 构建配置字典
    user_config = {
        'provider': config.provider,
        'api_key': decrypted_key,
        'model_name': config.model_name,
        'api_base_url': config.api_base_url
    }
    
    # 创建用户专属的AI服务实例
    try:
        return AIService(user_config=user_config)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"初始化AI服务失败: {str(e)}"
        )


async def get_ai_service_dependency(
    current_user = Depends(None),  # 将在使用时替换为真实的get_current_user
    db: Session = Depends(None)     # 将在使用时替换为真实的get_db
) -> AIService:
    """
    FastAPI依赖注入：获取当前用户的AI服务
    
    这是一个占位函数，实际使用时需要在各个API中明确指定依赖
    """
    if current_user is None:
        raise HTTPException(status_code=401, detail="需要登录")
    
    return get_user_ai_service(current_user.user_id, db)

