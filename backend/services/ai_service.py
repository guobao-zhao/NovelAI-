"""
AI服务 - 调用大模型进行分析和改造
"""
from typing import Dict, Optional
import json
try:
    import openai
except ImportError:
    openai = None

try:
    import dashscope
    from dashscope import Generation
except ImportError:
    dashscope = None

from config import settings


class AIService:
    """AI服务类"""
    
    def __init__(self):
        """初始化AI服务"""
        self.use_dashscope = False
        self.use_openai = False
        
        # 优先使用阿里百炼
        if settings.DASHSCOPE_API_KEY:
            if dashscope is None:
                print("警告：未安装dashscope库，请运行: pip install dashscope")
            else:
                dashscope.api_key = settings.DASHSCOPE_API_KEY
                self.use_dashscope = True
                print("✅ 使用阿里百炼（DashScope）")
        
        # 备选OpenAI
        elif settings.OPENAI_API_KEY:
            if openai is None:
                print("警告：未安装openai库")
            else:
                openai.api_key = settings.OPENAI_API_KEY
                self.model = settings.OPENAI_MODEL
                self.use_openai = True
                print("✅ 使用OpenAI")
    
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
                    model='deepseek-r1',  # 使用通义千问Plus模型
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


# 创建全局AI服务实例
ai_service = AIService()

