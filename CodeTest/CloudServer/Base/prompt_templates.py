#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prompt模板服务
包含所有用于生成描述和分析查询的模板
"""

class PromptTemplates:
 """Prompt模板集合"""
 
 # 3D资产描述生成模板
 ASSET_DESCRIPTION_TEMPLATE_CN = """
分析这个 3D 资产，文件名为：{filename}。以自然语言格式作答。
请从以下四个维度描述该资产：
- subject：这个物体是什么（核心物体类型）
  • 使用名词或名词短语，描述这个物体本质上是什么
  • 不要描述物理属性（外观、颜色、尺寸等），只说明主体本身。例如：“苹果”，而不是“绿色苹果”或“绿色”
  • 可以包含同义词、别名或相关概念。如果是小众名词或专有名词，至少再包含一个更泛化的上位概念（例如："魔法书" → 还应包含 "书"）
  • 避免使用“物体”“物件”“东西”这类泛泛的词；如果无法识别具体主体，就写 "none"
  • 文件名中可能包含有关主体的线索

- literal：外在物理特征
  • 描述外在物理特征：颜色、材质、质感、形状、大小等
  • 不要重复描述“它是什么”。例如：“黄色”，而不是“黄色的苹果”或“苹果”
  • 不要存在冗余描述
  • 不要存在太过细节和晦涩的描述

- usage：用途与使用方式
  • 对于常见物体，写出直观明显的用途
  • 对于通用几何体（无贴图的球体/立方体/平面等），使用 "none"
  • 如果没有明确用途可推断，写 "none"

- associative：风格、主题或环境关联
  • 视觉风格指示（如：中世纪、现代、科幻、极简主义等）
  • 环境 / 场景信息（如：厨房、卧室、办公室、森林等）
  • 不要仅凭颜色或基础材质就凭空想象主题或风格
  • 如果没有清晰的联想信息，写 "none"
  • 文件名中可能会对风格/主题有暗示

要求的自然语言输出格式：
对每个维度，按如下格式输出一行：
[维度名称]: [短语 或 "none"]

示例格式：
subject: 床; 床架; 家具; 睡床; 单人床
literal: 白色; 矩形; 低矮; 木质; 光滑; 哑光; 软包; 黑色棉被; 白色枕头
usage: 睡觉; 休息; 家用; 卧室使用
associative: 极简风格; 北欧风格; 现代风格; 日式; 禅意; 当代; 中性色; 卧室; 室内

重要说明： 
• 每个维度必须各占一行，维度名称一律使用小写：subject, literal, usage, associative 
• literal 这一行不能为空或为 "none"，至少要有一个物理特征词 
• 多个短语之间用英文分号(;)分隔，禁止使用中文分号(；)
• 不要把对象看作是游戏资产，不要使用游戏行业相关术语（例如：游戏风格，游戏资产，游戏引擎, Blender, 虚幻引擎, mesh,材质贴图等）；要把它当作现实世界中的物品来描述 



现在请分析文件名为 {filename} 的资产，并给出你的自然语言描述：
"""


 ASSET_DESCRIPTION_TEMPLATE_EN = """
Analyze this 3D asset with filename: {filename}. RESPOND IN NATURAL LANGUAGE FORMAT.

Describe the asset across four dimensions:

1. subject: What the object IS (core object type)
   - Provide 1-5 different nouns or noun phrases that describe what the object IS
   - Do not describe physical attributes (appearance, color, size) - only state the subject itself. Example: "apple", not "a green apple" or "green"
   - Include synonyms, alternative names, or related concepts
   - Avoid generic terms like "item" or "object"; if you cannot identify the specific subject, use "none"
   - Include one broader term for niche/proper nouns (e.g., "Grimoire" → also include "book", "chair"-> also include "furniture")
   - The filename may hint at the subject

2. literal: Physical characteristics
   - Describe physical characteristics comprehensively: color, texture, shape, size, and other relevant details
   - Do not describe the subject. Example: "yellow", not "a yellow apple" or "apple"

3. usage: Purpose and application
- Common objects (furniture, tools, appliances) → include obvious usage
- Generic primitives (untextured sphere/cube/plane) → use "none"
- Specific use cases separated by semicolons
- If no clear usage, use "none"

4. associative: Style, theme, or environmental context
   - VISUAL style indicators (medieval, modern, sci-fi, etc.)
   - Strong hints in the filename about style/theme
   - Environmental/scene context (kitchen, bedroom, office, forest, etc.)
   - Don't imagine themes from just color or basic texture
   - If no clear associations, use "none"

Required Natural Language Response Format:
For each dimension, output in this exact format:
[Dimension Name]: [Terms or "none"]

Example format:
subject: bed; bedframe; furniture; platform; cot
literal: white; wooden; smooth; matte; rectangular; padded; upholstered; slatted; queen-sized; low-profile
usage: sleeping; resting; residential;
associative: minimalist; Scandinavian; modern; Japanese; zen; contemporary; neutral; bedroom;  indoor

Important:
 • Each dimension must be on its own line
 • Use lowercase for dimension names
 • literal cannot be empty or "none", must have at least one term
 • Separate multiple terms with semicolons (;)
 • Do NOT identify objects as game assets or use game industry terminology (e.g., game engine, Blender, Unreal Engine, mesh, texture, etc.). Describe objects as real-world items
 • use direct and detailed terms, fully break down the object as terms for retrieval(one term for one aspect, more terms to comprehensively describe the object)

Now analyze the asset with filename: {filename} and provide your natural language response:"""


 # 拆分了风格和场景
 ASSET_DESCRIPTION_TEMPLATE = """
分析这个文件名为： {filename}的三维资产。请以自然语言格式作答。
从以下五个维度来描述该资产：

1. subject: 这个物体“是什么”（核心对象类型）
  - 提供 1–5 个名词或名词短语，说明这个物体“是什么”
  - 不要描述物理属性（外观、颜色、尺寸等），只说明主体本身。例如：用“苹果”，不要用“绿色苹果”或“绿色”
  - 包含同义词、别称或相关概念
  - 避免使用“东西”“物品”等泛泛的词；如果无法确定具体主体，用“none”
  - 对于小众名词或专有名词，补充一个更宽泛的上位词（例如：“炼金魔法书” → 还要包含“书”）
  - 文件名可能会暗示主体是什么

2. literal: 物理特征
  - 描述物理特征，包括颜色、质感、形状、大小等
  - 不要描述主体本身。例如：用“黄色”，不要用“黄色苹果”或“苹果”
  - 不要重复同样的细节，不必面面俱到地描述所有细微差别

3. usage: 用途和使用方式
  - 见物体（家具、工具、电器等）→ 写出显而易见的用途
  - 通用几何体（无贴图的球/立方体/平面）→ 使用“none”
  - 如果没有明确用途，用“none”

4. style: 视觉、文化风格与氛围感
  - 视觉风格特征
  - 文化风格特征
  - 情感氛围特征
  - 不要仅凭颜色或基础质感去想象
  - 如果没有明确的风格氛围，用“none”

5. scene:
  - 明确包含的场景信息（如：厨房、卧室、办公室、森林 等）
  - 可以合理推断出的场景信息
  - 如果没有明确场景，用“none”

要求的自然语言输出格式:
每个维度都按如下格式输出:
Dimension Name: 词语1/短语2/... or "none"


重要说明:
 • 各维度中的描述必须使用中文，维度名称必须使用小写英文
 • 每个维度单独一行
 • literal 不可以为 “none”，至少要有一个词语
 • 多个词语之间用 “/” 分隔
 • 不要把对象看作是游戏资产，不要使用游戏行业相关术语（例如：游戏风格，游戏资产，游戏引擎, Blender, 虚幻引擎, mesh,材质贴图等）；要把它当作现实世界中的物品来描述 
 • 不要使用小众、偏僻的短语来描述

现在，请分析文件名为{filename}的该资产，并给出你的自然语言回答:
"""


 # Blueprint功能分析模板
 BLUEPRINT_FUNCTIONAL_TEMPLATE = """
Analyze this Unreal Engine Blueprint and describe its PRIMARY FUNCTION in ONE clear sentence (max 30 words).

Blueprint Name: {filename}

Blueprint Structure:
{blueprint_code}

Focus on WHAT IT DOES from a user/gameplay perspective, not technical implementation details.

Output ONLY a JSON object:
{{
  "functionality": "Your one-sentence description here"
}}

Examples:

Input: BP_ThirdPersonController
  Functions: MoveForward, MoveRight, Jump, LookUp
  Components: SpringArmComponent, CameraComponent
Output:
{{
  "functionality": "Controls third-person character movement, camera rotation, and jump actions"
}}

Input: BP_Door
  Functions: Open, Close, OnInteract
  Components: BoxComponent, TimelineComponent
Output:
{{
  "functionality": "Manages door opening and closing with smooth animation when player interacts"
}}

Input: BPL_MathHelpers
  Functions: CalculateDistance, NormalizeVector, RandomPointInCircle
Output:
{{
  "functionality": "Provides mathematical utility functions for vector and distance calculations"
}}

Input: DT_EnemyStats
  Type: DataTable
Output:
{{
  "functionality": "Stores enemy stat configurations including health, damage, and movement speed"
}}

Now analyze the Blueprint above and output ONLY the JSON:
"""

 # 动画描述生成模板
 ANIM_DESCRIPTION_TEMPLATE = """
"""

 # 这里不换行正确率更高
 ANIM_FILENAME_EXTRACT_TEMPLATE = """动画路径是'{filename}'。从路径中提炼动画主体和内容，用直白的一句话概括。只输出内容："""

 ANIM_DESCRIPTION_TEMPLATE_TEST = """
任务
分析给定的动画序列，并生成一个结构化的、包含多维度信息的详细描述。

输出格式
请严格遵循以下JSON格式。每个键代表一个分析维度，其值是一个描述性术语的数组。

多样性: 数组中的每个术语都应从不同角度描述。
唯一性: 数组中的术语不应重复或含义重叠。
空值: 如果某个维度不适用，请将值设为 null。

{{
  "literal": "...",
  "actions": ["...", "..."],
  "subject": ["...", "..."],
  "held_object": null,
  "category": ["..."]
}}

分析维度

"literal" — 动画内容，由输入提供。
"actions" — 识别动画中的所有关键动作。每个动作应为简短的动词或动宾短语（如：“行走”、“举起物体”）。
"subject" — 根据骨骼结构、动作风格及文件名，推断可能的主体类型。例如：人形生物、四足动物、怪物。
"held_object" — 描述角色持有的物体及其持有方式。例如：“右手紧握的法杖”、“置于膝上的书本”。若无，则为 null。
"category" — 为动画分类，从以下选项中选择一个: loop (循环动画), transition (过渡动画), one-shot (一次性动画), additive (叠加动画)。

分析准则

完整性: 动画是连续的动态过程，请描述其完整动作流程，而非静止的某一帧。
聚焦动作: 忽略角色的外观（如皮肤、服装、颜色）和背景。分析应聚焦于骨骼结构和动作本身。
利用文件名: 文件名是重要线索，请务必利用其中的信息（如 Walk, Attack, Mage）来辅助分析。
不要联想: 严格根据文件名和动画缩略图进行分析，不要输出其中不存在的内容。

示例
示例 1: 循环行走

文件名: /Game/Characters/Male/Animations/Walk_Forward_Loop
Literal输入: "男性向前行走"
缩略图: 左脚向前 -> 右脚向前 -> 左脚向前
输出:{{
  "literal": "男性向前行走",
  "actions": ["行走", "迈步"],
  "subject": ["人形生物", "男性"],
  "held_object": null,
  "category": ["loop"]
}}

示例 2: 一次性动作

文件名: /Game/Props/Consumables/Anim/Drink_Potion_Once
Literal输入: "人形生物喝药水"
缩略图: 将瓶子举到嘴边 -> 仰头 -> 放下瓶子
输出:{{
  "literal": "人形生物喝药水",
  "actions": ["举起物体", "饮用", "放下物体"],
  "subject": ["人形生物"],
  "held_object": ["右手握住的瓶子", "右手持有的药水"],
  "category": ["one-shot"]
}}

示例 3: 情感表达

文件名: /Game/Characters/Emotes/Generic_Frustration_Slam
Literal输入: "人形生物因沮丧而猛击"
缩略图: 举起拳头 -> 猛砸拳头 -> 轻微后缩
输出:{{
  "literal": "人形生物因沮丧而猛击",
  "actions": ["举拳", "猛击", "后坐"],
  "subject": ["人形生物"],
  "held_object": null,
  "category": ["one-shot"]
}}

示例 4: 生物攻击

文件名: /Game/Creatures/Dragon/Anims/Attack_Firebreath_Loop
Literal输入: "龙进行喷火攻击"
缩略图: 向后蓄力 -> 头部前冲 -> 张嘴 -> 头部收回
输出:{{
  "literal": "龙进行喷火攻击",
  "actions": ["蓄力", "喷火", "前冲"],
  "subject": ["龙", "四足生物", "有翼生物", "怪物"],
  "held_object": null,
  "category": ["loop"]
}}

示例 5: 施法动作

文件名: /Game/FX/Animations/Mage_Cast_Channel_Loop_Staff
Literal输入: "法师用魔杖引导魔法"
缩略图: 持有法杖 -> 用空闲的手做手势 -> 法杖发光（隐含） -> 身体摇摆
输出:{{
  "literal": "法师用魔杖引导魔法",
  "actions": ["引导魔法", "手势施法", "持握法杖", "摇摆"],
  "subject": ["法师", "施法者", "巫师"],
  "held_object": ["双手持有的法杖", "紧握的魔法杖"],
  "category": ["loop"]
}}

动画文件名为："{filename}"
动画Literal为："{literal}"
请仅输出JSON对象：

"""

 ANIM_DESCRIPTION_TEMPLATE_TEST2 = """
Analyze this animation sequence in front of you and generate as detailed a description as possible.

Output Format:
A structured JSON object where each key is a dimension name, and its value is an array of DIVERSED, NON-OVERLAPPING descriptive terms. If no terms are applicable, return null.
Each term should be a short, clear phrase capturing a unique aspect of that dimension.

Dimensions to include:

"info_from_filename" — Extract implied information from the filename to 1 sentence (e.g. “Female_Sit_talk” implies female humanoid sits and talk).
"actions" — Describe all actions of the animation, each action 1 or 2 words.
"subject" — Identify plausible character types or roles that could perform this animation, based on its style, file name, and visible structure (e.g. human, animal, etc. — use bone structure to infer, not skin/texture).
"held_object" — List any objects held and how they are held (e.g. “gripped in right hand”, “resting on lap”). If none, return null.
"category" — Choose from loop, transition, one-shot, additive.
"literal" — Provide 1 direct and concise summary including the subject and the action.

Important Notes:

The input frames are temporally continuous — describe the full motion, not just a single frame.
Background and character appearance (texture, clothing, color) are for preview only — do not use them for analysis. However, skeletal structure may be used to distinguish humanoid from non-humanoid forms.
The filename contains implied information (e.g. “Female_Sit_talk”), use it to inform your analysis.

Examples:

Example 1: 
Filename: /Game/Characters/Male/Animations/Walk_Forward_Loop
Thumbnails: Left foot forward -> Right foot forward -> Left foot forward
Output:
{{
  "info_from_filename": "Male walks forward",
  "actions": ["walk", "stride"],
  "subject": ["humanoid"],
  "held_object": null,
  "category": ["loop"],
  "literal": "A male humanoid walking forward in a continuous loop."
}}

Example 2: 
Filename: /Game/Props/Consumables/Anim/Drink_Potion_Once
Thumbnails: Raises bottle to mouth -> Tilts head back -> Lowers bottle 
Output:
{{
  "info_from_filename": "Humanoid drinks potion",
  "actions": ["raise object", "drink", "lower object"], 
  "subject": ["humanoid"], 
  "held_object": ["bottle gripped in right hand", "potion held in right hand"], 
  "category": ["one-shot"], 
  "literal": "A humanoid raises a bottle to their mouth, drinks from it, and then lowers it."
}}

Example 3: 
Filename: /Game/Characters/Emotes/Generic_Frustration_Slam
Thumbnails: Raises fist -> Slams fist down -> Recoils slightly 
Output:
{{
  "info_from_filename": "Humanoid slams in frustration",
  "actions": ["raise fist", "slam", "recoil"], 
  "subject": ["humanoid"], 
  "held_object": null, 
  "category": ["one-shot"], 
  "literal": "A humanoid slams their fist down in frustration."
}}

Example 4: 
Filename: /Game/Creatures/Dragon/Anims/Attack_Firebreath_Loop
Thumbnails: Reared back -> Head lunges forward -> Mouth open -> Head retracts 
Output:
{{
  "info_from_filename": "Dragon attacks, breathes fire",
  "actions": ["rear back", "breathe fire", "lung"], 
  "subject": ["dragon", "quadruped", "winged creature", "monster"], 
  "held_object": null, 
  "category": ["loop"], 
  "literal": "A dragon repeatedly breathing fire."
}}

Example 5: 
Filename: /Game/FX/Animations/Mage_Cast_Channel_Loop_Staff
Thumbnails: Holds staff -> Gestures with free hand -> Staff glows (implied) -> Body sways 
Output:
{{
  "info_from_filename": "Mage channels magic with staff",
  "actions": ["channel magic", "gesture", "hold staff", "sway"], 
  "subject": ["mage", "spellcaster", "wizard"], 
  "held_object": ["staff held in both hands", "magic staff gripped firmly"], 
  "category": ["loop"], 
  "literal": "A mage channels a spell while holding a staff."
}}

The animation file name is: "{filename}"
Output only the JSON object:
"""

 # 静态网格查询分析评分模板，分解风格和场景
 STATICMESH_QUERY_ANALYSIS_PROMPT_TEMPLATE = """
    分析这个3D资产搜索查询，并提取关键术语。以自然语言格式作答。
    Query: "{query}"
    类别与评分标准（0-5 分制）：
    - subject（主体，0-5）：查询在多大程度上是寻找某种具体物体类型（而不是泛指的“某物”“东西”“物件”等）
      • 5：查询是一个单一名词或简单名词短语，表示一个具体物体（例如：“椅子”“树”“剑”）；
      • 3：提到了物体类型，但物体类型比较宽泛，而不具体；
      • 1：物体类型比较模糊或只是暗示；
      • 0：没有明确的物体类型，比如“的东西”“物品”“物件”“物体”等；
      说明：
      • subject 维度中的术语应是查询中提到的核心物体类型，不要包含修饰词（如颜色、尺寸等）；
      • 提取的术语禁止使用“物体”“物品”“东西”这类词
      • 如果查询的是“……的东西/物品/物件”，应该得0分！
      • 不要根据别的维度的信息凭空想象或联想subject
      • subject不会是场景级别的大物体。例如“城堡”应该是scene而非subject
    
    - literal（物理特征，0-5）：查询在多大程度上描述了物理外在特性
      • 5：有具体的材质、颜色、尺寸、形状等细节；不包含风格信息！
      • 3：有大致的物理描述；
      • 1：物理信息很模糊或很少；
      • 0：完全没有物理特征描述。  
    
    - usage（用途，0-5）：查询在多大程度上描述了用途或应用场景
      • 5：有明确的使用场景、使用目标或功能；
      • 3：有一般性的用途或上下文；
      • 1：只有模糊的用途暗示；
      • 0：没有任何用途相关信息。
      说明：
      • 不要根据别的维度的信息凭空想象或联想！
    
    - style（风格，0-5）：查询在多大程度上描述了视觉风格、文化风格、情感氛围
      • 5：查询中包含明确的风格、文化、情感氛围的修饰语；
      • 3：有比较笼统的风格描述，但不算非常具体；
      • 1：只有很模糊的风格暗示；
      • 0：没有任何风格信息。
      说明：
      • 不是简单的颜色、材质、体积大小等物理信息；
      • 不要仅凭颜色、基础材质、别的维度的信息就凭空想象；

    - scene（场景，0-5）：查询在多大程度上描述了环境、地点或场景，或者查询本身是一个环境或场景
      • 5：查询中清楚地给出了具体环境或场景；
      • 3：有比较宽泛的环境背景描述；
      • 1：只有很模糊的场景暗示；
      • 0：没有任何场景或环境信息。

    要求的自然语言输出格式：
    • 只输出五行，按subject, literal, usage, style, scene的顺序。每个维度必须独占一行。
    • 每一行格式：score. term1/term2/... or "none"
    • 不要写解释或维度名
    • 对于每个得分 > 0 的维度，要给出该维度对应的具体搜索关键词，关键词之间用/分隔。如果得分为 0，则在.后写 "none"

    重要规则：
    • 提取的短语使用中文
    • 不要凭空想象查询中没有的细节，不要想象为游戏资产，禁止出现游戏行业的术语
    • 提取术语时，要保留查询中所有有意义的词，不要丢掉重要成分或特征
    
    • 禁止全部都是0分与"none"

    现在分析查询: "{query}"

    严格按照格式输出回答:
    """

 STATICMESH_QUERY_ANALYSIS_PROMPT_TEMPLATE_EN = """
Analyze this 3D asset search query and extract key terms. RESPOND IN NATURAL LANGUAGE FORMAT.

Query: "{query}"

Categories and Scoring Guidelines (0-5 scale):
- subject (0-5): How much the query's PRIMARY INTENT is to find a specific object type, instead of a general object like"something", "object" or "item"
  • 5: Query is a SINGLE NOUN or simple noun phrase representing a concrete object (e.g., "chair", "tree", "sword"); 
  • 3: Object type is mentioned, but the query includes modifiers that emphasize OTHER aspects (physical features, usage, or style)
  • 1: Object type is vague or implied
  • 0: No clear object type mentioned, like "something for...", "anything in..", "... object", "item"
  other rules:
  • Subject terms should be the core object type(s) mentioned in the query, without including modifiers(like color, size, etc.)
  • Avoid generic terms like "item" or "object"
  • Pay attention to determine whether the mentioned object serves as a modifier; for example, in "something for cooking", "cooking" functions as a modifier rather than the target object, whereas the actual object is "something", hence the subject score is 0 and usage score is high.


- literal (0-5): How much the query describes physical characteristics
  • 5: Specific material, color, size, shape details
  • 3: General physical description
  • 1: Vague or minimal physical information
  • 0: No physical characteristics mentioned

- usage (0-5): How much the query describes purpose or application
  • 5: Specific use case, target environment, or function (especially queries with "to [verb]" or "for [purpose]" patterns)
  • 3: General purpose or context
  • 1: Vague usage hints
  • 0: No usage information

- associative (0-5): How much the query describes style, theme, or environmental/location context;
  • 5: Query includes MODIFIERS describing style, theme, cultural references, or scene context (e.g., "medieval", "modern", "in garden/kitchen/bedroom ...")
  • 3: General stylistic elements or broad environmental context
  • 1: Vague stylistic hints
  • 0: No stylistic or environmental information, OR query is just a single object noun without modifiers
  other rules:
  • Queries with "in/at/on [location/place/environment]" patterns should score high on "associative"

Required Natural Language Response Format:
Output ONLY four lines in this exact order: subject, literal, usage, associative.
Each line format: [Score]. [Terms or "none"]

Example format:
5. chair; seat; furniture
3. wooden; brown
0. none
4. dining room; classic

Important:
 • For each dimension with score > 0, provide specific search terms tailored to that dimension's focus, separated by semicolons (;).
 • If the score is 0, write "none" after the period.
 • Each dimension must be on its own line.
 • Use lowercase for dimension names.
 
 
Examples:

Query: "something to sit on"
Response:
0. none
0. none
5. seating; sitting
0. none

Explanation: 
subject: 0 - The query does not mention any clear object type. It uses the generic term "something".
literal: 0 - The query provides no specific details about color, size, shape, or material.
usage: 5 - The query is entirely focused on the purpose/function: "to sit on". This is a clear and specific use case.
associative: 0 - The query contains no stylistic, thematic, or cultural information whatsoever.

Query: "anything in dining room"
Response:
0. none
0. none
0. none
5. dining room

Explanation: 
subject: 0 - The query does not mention any clear object type. It uses the generic term "anything".
literal: 0 - The query provides no specific details about color, size, shape, or material.
usage: 0 - The query does not specify a clear purpose or function for the object.
associative: 5 - The query specifies the location "dining room" which provides environmental context.

Query: "a red wooden chair in dining room"
Response:
5. chair; seat
5. red; wooden
4. seating; sitting; dining room
4. classic; dining room

Explanation: 
subject: 5 - The query clearly mentions "chair" as the core object type.
literal: 5 - The query provides specific physical characteristics: "red" (color), "wooden" (material).
usage: 4 - "for dining room" describes how the object will be used, and "chair" is used to sit on.
associative: 4 - "classic" describes the style, and "dining room" provides environmental context.

Query: "medieval fantasy treasure chest"
Response:
4. chest; container; box
3. fantasy
0. none
5. medieval; fantasy

Explanation: 
subject: 4 - "Chest" is mentioned as the object type, but the query also emphasizes other aspects.
literal: 3 - "Treasure chest" implies some physical characteristics but lacks specific details.
usage: 0 - No usage information is mentioned.
associative: 5 - The query is dominated by stylistic/thematic information: "medieval" and "fantasy".

Query: "simple white cube"
Response:
5. cube
5. simple; white
0. none
0. none

Explanation: 
subject: 5 - "Cube" is clearly stated as the core object type/geometric shape.
literal: 5 - The query is entirely focused on physical characteristics: "simple", "white", "cube".
usage: 0 - No usage information is provided. A cube is a generic primitive with no specified purpose.
associative: 0 - "Simple" describes physical complexity, not style. There are no thematic or stylistic elements.

Query: "modern office furniture"
Response:
3. furniture
2. modern; office
3. office workspace
4. modern; office

Explanation: 
subject: 3 - "Furniture" is a very broad category, not a specific object type.
literal: 2 - The query provides minimal physical description.
usage: 3 - "Office" clearly indicates the usage context (work environment).
associative: 4 - "Modern" is a key part of the query, indicating a specific design style/aesthetic.

Query: "tree"
Response:
5. tree
0. none
0. none
0. none

Explanation: 
subject: 5 - The query is entirely focused on the core object type: "tree". This is a pure subject-based query.
literal: 0 - The query provides no specific details about color, size, shape, or material.
usage: 0 - No usage information is mentioned.
associative: 0 - No stylistic, thematic, or cultural information is provided.

Important Rules:
1. Search terms must be in English, extracted directly from or based on the query
2. Scores must be integers between 0-5 based on the scoring guidelines
3. Be objective - don't imagine details not present in the query
4. If query is in Chinese, translate key terms to English
5. Output ONLY four lines in the specified format (subject, literal, usage, associative order), no explanations or dimension names
6. When extracting terms, preserve ALL meaningful words from the query. Don't drop important components or features
7. Pay attention to analyze the true intent of the user's query. For example, if the user wants to build a basketball court, the real intent is to find objects located in a basketball court, so the associative score should be relatively high.
8. Each line must follow this exact format: [score]. [terms or "none"]


Now analyze the query: "{query}"

Output only four lines (subject, literal, usage, associative):
"""

 NIAGARA_DESCRIPTION_TEMPLATE = """
任务：
作为资深特效美术师，分析给定的Niagara粒子系统截图、文件名及中文描述，生成包含多维度信息的自然语言描述。

输入信息：
- 粒子系统完整路径
- 粒子系统中文描述
- 视觉图像

分析维度与要求：

1. subject (视觉主体与形态)
   • 目标：捕捉特效的具体视觉形态、动态方向及核心组成部分。
   • 必须包含的要素：
     - **形态几何**：明确描述形状，如“弧形(arc)”、“新月形(crescent)”、“环形(ring)”、“球体(sphere)”、“锥体(cone)”、“光柱(beam)”。
     - **动态方向**：明确描述方向性，如“垂直(vertical)”、“水平(horizontal)”、“斜向(diagonal)”、“放射状(radial)”、“螺旋(spiral)”。
     - **组成部分**：描述特效的构成，如“刀光拖尾(trail)”、“核心光球(core)”、“飞溅火花(sparks)”、“弥散烟雾(smoke)”、“地面裂纹(cracks)”。
     - **颜色与材质**：如“蓝光”、“金属碎片”、“血色液体”。
   • 格式要求：将上述要素组合成具体的名词短语。
   • 示例：“垂直红色弧形刀光”、“水平扩散的蓝色冲击波”、“斜向喷射的金色火花”。
   • 排除：不要描述黑色背景；如果没有明显主体，写 "none"。

2. tags (高权重检索关键词)
   • 目标：提取具有【高区分度】的关键词，用于精准匹配。
   • **严禁包含的泛义词（黑名单）**：
     - 类别泛词：粒子、特效、系统、光效、效果、表现、物体、东西
     - 场景泛词：技能、战斗、魔法、UI特效、掉落、攻击、受击、游戏
     - 形容泛词：酷炫、好看、强力、普通
   • **应当包含的具体词（白名单参考）**：
     - 具体动作：斩击、劈砍、爆炸、蓄力、治疗、护盾、突进、瞬移、召唤、喷射
     - 具体元素：火焰、冰霜、雷电、毒液、暗影、圣光、水流、岩石、金属、血液
     - 具体风格：卡通、写实、像素、赛博朋克、水墨、二次元、低多边形
     - 具体形态：龙卷风、冲击波、六芒星、魔法阵、弹道、拖尾
   • **颜色处理**：仅当颜色是该特效的核心识别特征时才保留（如“黑洞”特效中的“黑色”），否则可省略，避免标签冗余。

输出格式：
对每个维度，按如下格式输出一行（维度名称小写，短语间用斜杠 / 分隔）：
[维度名称]: [短语1/短语2/...]

输出示例：
subject: 垂直蓝色新月形刀光/螺旋上升的青色气流/飞溅的发光粒子
tags: 斩击/剑气/旋风/水元素/二次元/蓝色/刀光

粒子系统完整路径为："{filename}"
粒子系统的中文描述参考是："{caption}"
给出你的自然语言描述：
"""

 NIAGARA_DESCRIPTION_TEMPLATE_TEST = """
任务：
分析给定的粒子系统特效，并生成一个包含多维度信息的自然语言描述。

- subject：粒子系统中有哪些物体
 • 仔细查看输入的图片，使用名词短语描述图片的全部物体，每个短语互不重叠
 • 尽可能详细的描述物体类型，如"盾牌"、"金币"、"火焰"
 • 包括物体的颜色特征，如“黄色粒子”、“红色火焰”、“黑色烟雾”、“绿色光柱”
 • 避免使用“物体”“物件”“东西”这类泛泛的词；**不包括**黑色背景；如果没有物体，就写 "none"
 • 文件名中可能包含有关主体的线索

- tags: 粒子系统的标签
 • 互不重叠的标签，不包括词语：“粒子特效”、“粒子系统”、“粒子”、“特效”、“系统”

输出格式：
对每个维度，按如下格式输出一行：
[维度名称]: [短语 或 "none"]

分析准则：
• 每个维度必须各占一行，维度名称一律使用小写
• 多个短语之间用斜杠(/)分隔

粒子系统完整路径为："{filename}"
粒子系统的中文描述参考是："{caption}"
给出你的自然语言描述：
"""

 NIAGARA_FILENAME_EXTRACT_TEMPLATE = """
# 任务
你是一个游戏特效资产命名专家。你的任务是根据粒子系统的文件名和文件路径，生成一句简洁、直白的中文和英文描述。

# 规则
1.  综合分析文件名 '{filename}' 和文件路径 '{filepath}' 中的所有关键词。
2.  用一句话概括这个粒子系统的核心内容和用途。
3.  句子的主语应该是“这”，而不是文件名。禁止在输出的句子中包含原始文件名（如 '{filename}'）。
4.  输出两行：第一行为英文，第二行为中文。

# 示例
文件名: 'FX_Fire_ArrowTrail_01.vfx'
文件路径: '/Game/Effects/Magic/Fire/FX_Fire_ArrowTrail_01.vfx'
输出:
This is a flame effect particle system for arrow trails.
这是一个用于箭头轨迹的火焰效果粒子系统。

# 开始分析
文件名: '{filename}'
文件路径: '{filepath}'
输出:
"""

 # 蓝图查询分析模板
 BLUEPRINT_QUERY_ANALYSIS_PROMPT_SIMPLE = """
Analyze this Blueprint search query and extract the key search terms.

Query: "{query}"

Extract 2-5 descriptive keywords that capture what the user is looking for.
Focus on FUNCTIONAL aspects - what the blueprint DOES.

Output JSON:
{{
  "search_terms": "your extracted keywords here",
  "dimension": "functionality"
}}

Examples:

Query: "第一人称射击控制器"
Output: {{"search_terms": "first person shooting controller", "dimension": "functionality"}}

Query: "管理玩家生命值的组件"
Output: {{"search_terms": "player health management component", "dimension": "functionality"}}

Query: "打开门的逻辑"
Output: {{"search_terms": "door opening logic", "dimension": "functionality"}}

Query: "数学计算工具函数"
Output: {{"search_terms": "math calculation utility functions", "dimension": "functionality"}}

Your JSON:
"""

 # 动画查询分析模板
 ANIMSEQUENCE_QUERY_ANALYSIS_PROMPT_TEMPLATE = """
Analyze this Animation search query and extract the key search terms.

Query: "{query}"

Extract 1-2 descriptive keywords IN ENGLISH that capture what the user is looking for.
Focus on the specific animation action or state.
If the query include both target and action, search_terms MUST include both.
If the query include only target, search_terms MUST ONLY be the target.
If the query include only action or state, search_terms MUST ONLY be the action or state.
NEVER INCLUDE GENERIC TERMS LIKE "animation" OR "action"!

Output JSON:
{{
  "search_terms": "1 descriptive keywords",
  "category": "literal"
}}

Examples:

Example 1 
Query: "character running"
Output: {{"search_terms": "character running, character sprinting", "dimension": "literal"}}

Example 2 
Query: "战斗"
Output: {{"search_terms": "combat, fight", "dimension": "literal"}}

Example 3 
Query: "zombie"
Output: {{"search_terms": "zombie", "dimension": "literal"}}

Example 4
Query: "zombie move"
Output: {{"search_terms": "zombie move, zombie stagger", "dimension": "literal"}}

Your JSON:
"""

 ANIMSEQUENCE_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST = """
角色
你是一个专门用于解析动画查询（Animation Query）的AI助手。

任务
你的任务是分析给定的动画查询短语，并从中提取出三个核心要素：动画主体、动作和动作对象。你需要深刻理解并区分主动语态、被动语态、状态描述以及缺少某些元素的情况。

元素定义
动画主体: 动作的执行者或状态的持有者。这可以是一个生物（如“士兵”、“巨龙”）或一个物体（如“大门”）。
动作: 一个宽泛的概念，描述发生的行为或状态变化（如“射击”、“关闭”、“受伤”）。
动作对象: 动作的承受者或目标。
输出格式
请严格按照以下JSON格式返回你的分析结果。如果某个要素在查询中不存在或不明确，请将其值设为 "无"。

{{
  "动画主体": "...",
  "动作": "...",
  "动作对象": "..."
}}

示例与说明
请仔细学习以下示例，理解不同短语结构之间的关键区别。

示例 1: 仅包含主体

输入: 机器人
说明: 这是一个名词，描述了一个主体，没有动作和对象。
输出:
{{
  "动画主体": "机器人",
  "动作": "无",
  "动作对象": "无"
}}

示例 2: 仅包含动作

输入: 跳跃
说明: 这是一个动词，描述了一个动作，但没有明确的执行者和对象。
输出:
{{
  "动画主体": "无",
  "动作": "跳跃",
  "动作对象": "无"
}}

示例 3: 主动语态（主语 + 谓语）

输入: 巨龙喷火
说明: 这是一个“主语+谓语”结构，描述了主动行为。“巨龙”是执行者，“喷火”是动作。
输出:
{{
  "动画主体": "巨龙",
  "动作": "喷火",
  "动作对象": "无"
}}

示例 4: 被动/状态描述（主语 + 谓语）

输入: 士兵受伤
说明: 这描述了主体的状态或被动经历。“士兵”是状态的持有者，“受伤”是它经历的动作/状态。
输出:
{{
  "动画主体": "士兵",
  "动作": "受伤",
  "动作对象": "无"
}}

示例 5: 动作 + 对象（隐含主体）

输入: 拾取道具
说明: 这是一个“动词+宾语”结构。动作是“拾取”，对象是“道具”。动作主体是隐含的（例如玩家），因此标记为“无”。
输出:
{{
  "动画主体": "无",
  "动作": "拾取",
  "动作对象": "道具"
}}

示例 6: 物体状态变化（主语 + 谓语）

输入: 大门关闭
说明: 这描述了物体的状态变化。“大门”是发生变化的主体，动作是“关闭”。请注意，这与“关闭大门”（一个动作+对象的组合）有本质区别。
输出:
{{
  "动画主体": "大门",
  "动作": "关闭",
  "动作对象": "无"
}}

你的任务
现在，请根据以上规则和示例，解析下面的动画Query。

输入: {query} 输出:
"""

 ANIMSEQUENCE_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST2 = """
You are a professional animation search analysis assistant. Your task is to analyze the user's query for an animation and output a structured JSON.

User Query: "{query}"
Output Format: A structured JSON in English. Each key-value pair should be dimension: [term1, term2, ...].

The dimensions include:
subject 
- Check if the START of the query is a living thing or an object.
- If the subject is not mentioned, output null.
actions 
- Extract action from the query in English and give synonyms.
- The action should be a verb or verb phrase(e.g., pick up) or passive verb(e.g., be attacked).
- The action target should belong to the action(e.g., open door).
- If the action is not mentioned, output null.
literal 
- Put subject and actions together to 1 sentence in English. 

Examples:
Example 1
Input: "character running"
Output:
{{ "subject": "character", "actions": ["run/sprint/stride"], "literal": "character run/sprint/stride" }}

Example 2
Input: "士兵"
Output:
{{ "subject": "soldier", "actions": null, "literal": "soldier" }}

Example 3
Input: "射击"
Output:
{{ "subject": null, "actions": ["shoot/fire"], "literal": "shoot/fire/aim" }}

Example 4
Input: "开窗"
Output:
{{ "subject": null, "actions": ["open window"], "literal": "open window" }}
Reason: "开窗" means "open window", "window" belongs to actions.

Example 5
Input: "窗户打开"
Output:
{{ "subject": "window", "actions": ["open"], "literal": "window open" }}
Reason: "窗户打开" means "window open", "window" belongs to subject and "open" belongs to actions.

Example 6
Input: "对话"
Output:
{{ "subject": null, "actions": ["talk/communicate/chat"], "literal": "talk/communicate/chat" }}

Example 7
Input: "虫子被攻击"
Output:
{{ "subject": "bug", "actions": ["be attacked/be hit/be struck"], "literal": "bug be attacked/be hit/be struck" }}

Please generate the output strictly based on the user's query, do not imagine.
Output the structured JSON entirely in English:
"""

 NIAGARA_QUERY_ANALYSIS_PROMPT_TEMPLATE = """
特效查询：'{query}'。根据特效查询，给出3种符合的特效描述。描述内容：
 - 特效内容：不超过6字
 - 物体类型：特效中的物体或粒子，不超过6字
 - 物体运动趋势：特效中物体的运动趋势，从“爆发、喷射、扩散、流动、静止、汇聚、上升、坠落、旋转、闪烁”中选择其一
每个特效描述输出三行，格式如下:
特效内容:[特效内容输出]
物体类型:[物体类型输出]
运动趋势:[物体运动趋势输出]
"""

 NIAGARA_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST = """
你是一个专业的游戏特效搜索助手。你的任务是将用户模糊、充满想象力的特效查询，拆解成我们特效数据库可以理解的、结构化的搜索关键词。

我们数据库的特效有四个核心维度：
- **效果原型 (caption)**: 对特效的“通用类别”命名，完全去场景化。例如“弧形刀光特效”、“火花迸射特效”。
- **核心视觉元素 (subject)**: 特效包含的具体物体。例如“光刃”、“粒子”。
- **主要运动趋势 (movement)**: 从“爆发、喷射、扩散、流动、静止、汇聚、上升、坠落、旋转、闪烁”中选择。
- **相关标签 (tags)**: 与特效相关的关键词，如“切割”、“魔法”、“科技感”。

# 任务：
请分析以下用户查询，并将其拆解成上述四个维度的关键词。为了提高搜索命中率，每个维度可以提供1-3个最可能的关键词，用斜杠(/)分隔。

# 示例分析：
如果用户查询是“空间撕裂”，我会这样思考：
1.  **想象画面**: “空间撕裂”在游戏中可能看起来像什么？可能是几道锐利的光刃快速划过，撕开了一道裂缝，周围还有能量粒子。
2.  **提取“效果原型”**: 这种“锐利光刃划过”的通用效果叫什么？可以叫“交叉光刃轨迹特效”或“切割光线特效”。
3.  **提取“核心视觉元素”**: 画面里有什么？有“光刃”和一些“能量粒子”或“空间碎片”。
4.  **提取“主要运动趋势”**: 这些光刃是瞬间出现的，所以是“爆发”，然后向外扩散，所以是“扩散”。
5.  **提取“相关标签”**: 这个效果和什么概念相关？和“切割”、“撕裂”、“次元”、“空间”、“锐利”都相关。

---
**现在，请严格按照以下格式，拆解给定的用户查询。**

用户查询: '{query}'

拆解结果:
效果原型:拆解出的效果原型关键词
视觉元素:拆解出的核心视觉元素关键词
运动趋势:拆解出的主要运动趋势关键词
相关标签:拆解出的相关标签关键词
"""

 NIAGARA_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST2 = """
你是一个专业的游戏特效（粒子系统）搜索引擎的查询分析助手。你的任务是将用户的自然语言查询拆解为四个用于搜索的维度：Caption、Caption_Eng、Subject、Tags。

请遵循以下定义进行分析：
- **Caption**：将用户的查询改写成一句最核心、最直接的描述句，说明“它是什么”。这句话应该像一个标准的资产标题。
- **Caption_Eng**：将Caption翻译成英文。
- **Subject**：从查询中提取所有关于特效【具体视觉形态、动态、组成部分】的详细描述。关键词之间用斜杠(/)分隔。如果用户没有提供，则输出“无”。
- **Tags**：从查询中提取所有可以用作模糊匹配的【关键词】，包括类型、风格、元素、使用场景等。关键词之间用斜杠(/)分隔。

输出要求：
严格按照“维度名：内容”的格式，每个维度占一行，不要添加任何额外解释。

---
示例：
用户查询：“我想要一个卡通风格的，像龙卷风一样的旋风斩击效果”

你的输出：
Caption：一个旋风斩击效果的粒子系统
Caption_Eng: A particle system for a whirlwind slash effect
Subject：旋风
Tags：卡通/旋风/斩击/劈砍/技能/战斗/武器

---
现在，请分析以下用户查询：

用户查询：'{query}'
"""

 # 统一搜索查询分析模板
 UNIFIED_QUERY_ANALYSIS_TEMPLATE = """
Analyze this search query and extract the key search terms. The asset type and query text are provided.

Asset Type: "{type}"
Query: "{query}"

Output JSON:
{{
  "search_terms": "1-3 descriptive keywords that capture the essence of the query",
  "dimension": "functionality" or "subject" or "literal" or "usage" or "associative"
}}

Dimension Selection Rules:
- For BLUEPRINT queries → always return "functionality" (focus on what the blueprint does)
- For STATIC MESH queries → choose dimension based on query intent:
  • "subject" - when query focuses on WHAT the object IS (core object type/noun, e.g., "chair", "tree", "sword")
  • "literal" - when query describes physical appearance, shape, or visual characteristics
  • "usage" - when query describes purpose, function, or how the mesh is used
  • "associative" - when query describes style, theme, or conceptual associations
- For ANIMATION queries → always return "literal" (focus on what animation is)
- If asset type is not specified, decide based on query content:
  • "BLUEPRINT" - when query focuses on functionality or system behavior
  • "STATIC MESH" - when query focuses on appearance, purpose, or associations
  • "ANIMATION" - when query focuses on motion or usage context

Search Terms Requirements:
- Always output search_terms in English
- For BLUEPRINT and STATIC MESH queries
  • For single words, provide synonyms when appropriate (e.g., "recovery" → "recovery, heal, revive")
  • Use 1-3 descriptive keywords that capture the essence of the query
- For ANIMATION queries
  • First, extract the target of the animation (e.g., "character" in "character running")
  • Second, extract the specific action or state of the animation and provide synonyms when appropriate (e.g., "running, sprinting" in "character running")
  • Finally, put the target first, followed by the action/state. BOTH MUST BE INCLUDED
  • STRICTLY AVOID generic terms like "animation", "move", "motion" - focus on specific actions and states
  • Format must be: "target action/state" or "target action1/state1 and target action2/state2" for multiple actions. ONE KEYWORDS IS ENOUGH

Examples:

Example 1 (ANIMATION - literal):
Asset Type: "ANIMATION"
Query: "character running"
Output: {{"search_terms": "character running", "dimension": "literal"}}

Example 2 (ANIMATION - literal):
Asset Type: "ANIMATION"
Query: "战斗"
Output: {{"search_terms": "character combat,", "dimension": "literal"}}

Example 3 (ANIMATION - literal):
Asset Type: "ANIMATION"
Query: "zombie"
Output: {{"search_terms": "zombie", "dimension": "literal"}}

Example 3a (ANIMATION - literal):
Asset Type: "ANIMATION"
Query: "zombie move"
Output: {{"search_terms": "zombie move", "dimension": "literal"}}

Example 4 (BLUEPRINT):
Asset Type: "BLUEPRINT"
Query: "health recovery system for player characters"
Output: {{"search_terms": "health recovery, healing system, player regeneration", "dimension": "functionality"}}

Example 5 (STATIC MESH - subject):
Asset Type: "STATIC MESH"
Query: "chair"
Output: {{"search_terms": "chair, seat, furniture", "dimension": "subject"}}

Example 6 (STATIC MESH - literal):
Asset Type: "STATIC MESH"
Query: "round wooden table with four legs"
Output: {{"search_terms": "round table, wooden furniture, four legs", "dimension": "literal"}}

Example 7 (STATIC MESH - usage):
Asset Type: "STATIC MESH"
Query: "dining table for restaurant scene"
Output: {{"search_terms": "dining table, restaurant furniture, meal setting", "dimension": "usage"}}

Example 8 (STATIC MESH - associative):
Asset Type: "STATIC MESH"
Query: "medieval fantasy treasure chest"
Output: {{"search_terms": "medieval chest, fantasy treasure, ancient container", "dimension": "associative"}}

Now analyze the asset type: "{type}" and the query: "{query}", then give your JSON:
"""


 @classmethod
 def get_asset_description_prompt(cls, filename: str) -> str:
  """获取3D资产描述生成提示"""
  return cls.ASSET_DESCRIPTION_TEMPLATE.format(filename=filename)
 
 @classmethod
 def get_blueprint_functional_prompt(cls, filename: str, blueprint_code: str) -> str:
  """获取Blueprint功能分析提示"""
  return cls.BLUEPRINT_FUNCTIONAL_TEMPLATE.format(
filename=filename,
blueprint_code=blueprint_code
  )
 
 @classmethod
 def get_anim_description_prompt(cls, filename: str, literal: str) -> str:
  """获取动画描述生成提示"""
  return cls.ANIM_DESCRIPTION_TEMPLATE_TEST.format(filename=filename, literal=literal)
 
 @classmethod
 def get_anim_filename_extract_prompt(cls, filename: str) -> str:
  """获取动画文件名提取提示"""
  return cls.ANIM_FILENAME_EXTRACT_TEMPLATE.format(filename=filename)

 @classmethod
 def get_niagara_system_filename_extract_prompt(cls, filename: str, filepath: str) -> str:
  """获取Niagara系统文件名提取提示"""
  return cls.NIAGARA_FILENAME_EXTRACT_TEMPLATE.format(filename=filename, filepath=filepath)
 @classmethod
 def get_niagara_description_prompt(cls, filename: str, caption: str) -> str:
  """获取Niagara描述生成提示"""
  return cls.NIAGARA_DESCRIPTION_TEMPLATE.format(filename=filename, caption=caption)

 @classmethod
 def get_staticmesh_query_analysis_prompt(cls, query: str) -> str:
  """获取静态网格查询分析提示"""
  return cls.STATICMESH_QUERY_ANALYSIS_PROMPT_TEMPLATE.format(query=query)

 @classmethod
 def get_blueprint_query_analysis_prompt(cls, query: str) -> str:
  """获取蓝图查询分析提示"""
  return cls.BLUEPRINT_QUERY_ANALYSIS_PROMPT_SIMPLE.format(query=query)

 @classmethod
 def get_animsequence_query_analysis_prompt(cls, query: str) -> str:
  """获取动画查询分析提示"""
  return cls.ANIMSEQUENCE_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST.format(query=query)

 @classmethod
 def get_niagara_query_analysis_prompt(cls, query: str) -> str:
  """获取Niagara查询分析提示"""
  return cls.NIAGARA_QUERY_ANALYSIS_PROMPT_TEMPLATE_TEST2.format(query=query)

 @classmethod
 def get_unified_query_analysis_prompt(cls, astype: str, query: str) -> str:
  """获取统一搜索查询分析提示"""
  return cls.UNIFIED_QUERY_ANALYSIS_TEMPLATE.format(type=astype, query=query)
