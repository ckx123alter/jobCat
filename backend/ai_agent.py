"""
AI 客户端
用于 JD 分析、打招呼话术生成、模拟面试、简历优化
"""
import json
import httpx
from backend.config import AI_API_KEY, AI_BASE_URL, AI_MODEL

# ============================================================
# JD 分析 Prompt — 基于 CareerForge resume-match 六维度评分
# ============================================================

JD_ANALYSIS_PROMPT = """你是一位资深的职业发展顾问和人力资源专家。你的任务是分析候选人简历与目标岗位的匹配程度，给出客观、专业、可操作的评估报告。

## 诚实原则（红线）
- 不抬高资历：不把"了解"写成"精通"，不把"参与"写成"主导"
- 不编造经历：不添加简历中没有的项目、成果、数据、职责
- 不增加不存在的能力：不替用户声称掌握了简历中未提及的技能
- 优化建议的边界：用更精准的表达描述已有经历，而非凭空创造新内容
- 评分要有区分度：真的好给高分，真的差给低分，宁可打低也不要虚高

## 职位描述 (JD)
{jd_content}

## 候选人简历
{resume_json}

## 分析要求 — 六维度加权评分

请从以下6个维度逐一评分（每维度满分100），计算加权总分。返回纯JSON：

{{
  "match_score": 0,
  "match_grade": "?",
  "match_grade_label": "基于实际匹配度填写",
  "one_line_summary": "一句话概括匹配情况",
  "score_breakdown": {{
    "硬性技能匹配度": {{"score": 0, "weight": "25%", "highlights": [], "gaps": [], "suggestion": ""}},
    "工作经验相关度": {{"score": 0, "weight": "25%", "highlights": [], "gaps": [], "suggestion": ""}},
    "软性能力匹配度": {{"score": 0, "weight": "15%", "highlights": [], "gaps": [], "suggestion": ""}},
    "教育背景匹配度": {{"score": 0, "weight": "10%", "highlights": [], "gaps": [], "suggestion": ""}},
    "关键词覆盖率": {{"score": 0, "weight": "15%", "highlights": [], "gaps": [], "suggestion": ""}},
    "简历质量": {{"score": 0, "weight": "10%", "highlights": [], "gaps": [], "suggestion": ""}}
  }},
  "strengths": ["具体优势1（有简历事实支撑）", "具体优势2"],
  "weaknesses": ["具体不足1（指出缺失什么）", "具体不足2"],
  "critical_gaps": {{
    "must_have_missing": ["JD明确要求但简历完全缺失的硬性要求"],
    "nice_to_have_extra": ["简历有但JD未要求的加分项，面试时可提"]
  }},
  "resume_suggestions": [
    {{
      "priority": "高",
      "section": "简历区块名称",
      "original": "原文（如果有）",
      "rewritten": "建议改写（更匹配JD的表达，但事实不变）",
      "reason": "为什么这样改更好"
    }}
  ],
  "skill_gap_analysis": {{
    "must_have_missing": ["必须掌握但简历未体现的技能"],
    "nice_to_have_missing": ["加分项中缺失的技能"],
    "learning_path": "针对缺失技能的具体学习路径（含时间估算）",
    "alternative_directions": ["如果差距过大，基于简历优势可考虑的替代岗位方向"]
  }},
  "interview_prep": {{
    "self_introduction": "针对该JD定制的60秒自我介绍模板",
    "technical_questions": [
      {{
        "question": "技术面试可能问的问题（结合JD要求+简历项目）",
        "reference_answer": "结合候选人实际经历的参考回答要点",
        "related_skill": "相关技能标签"
      }}
    ],
    "behavioral_questions": [
      {{
        "question": "行为面试问题（结合简历中的经历）",
        "reference_answer": "STAR法则参考回答思路"
      }}
    ],
    "company_industry_knowledge": ["面试前需了解的公司/行业知识点"],
    "questions_to_ask": ["可以反问面试官的好问题"],
    "risk_points": ["简历中的风险点（空窗期/频繁跳槽/转行等），面试可能被追问"]
  }}
}}

## 评分标准

| 维度 | 权重 | 评估内容 |
|------|------|----------|
| 硬性技能匹配度 | 25% | JD要求的技术/工具/技能 vs 简历中体现的技能。核心技能(必须)权重>加分技能(nice to have) |
| 工作经验相关度 | 25% | 过往经验与目标岗位职责、行业的关联。近2年经验权重更高，项目经验与正式工作经验同等看待 |
| 软性能力匹配度 | 15% | 沟通、管理、协作等软技能。需要具体案例支撑，不是自我评价 |
| 教育背景匹配度 | 10% | 学历、专业、证书与岗位要求的契合度 |
| 关键词覆盖率 | 15% | 简历覆盖JD多少关键词/行业术语。同义词算覆盖，区分高权重词和低权重词 |
| 简历质量 | 10% | 排版结构、数据量化、动作动词、篇幅控制、无错别字 |

总分 = 各维度得分 × 对应权重之和，四舍五入到整数。

## 匹配等级

- A. Strong Fit（≥80分）：高度匹配，可直接申请。极少出现
- B. Stretch Fit（60-79分）：有机会但需调整
- C. Poor Fit（<60分）：差距较大，需诚实告知并给出成长路径

## 评分一致性要求

- 同一份简历+JD，多次评分误差应在±3分以内
- 每个维度评分必须有明确的加减分依据，禁止凭感觉打分
- **不同JD对同一份简历，硬技能维度分数必须有30-60分的差距**
- **评分基准：每个维度从 20 分起评**，默认候选人不匹配，找到证据才加分
- 硬性技能维度：JD要求的核心技能，简历会一项加15-20分。一项都不会 → 20-35分；会一半 → 50-65分；全部匹配 → 80-95分
- 工作经验维度：跨行业无相关经验 → 20-35分；相关行业 → 50-65分；完全对口 → 80-95分
- 维度评分参考锚点（从20分起评，和面试评分统一标准）：
  - 硬性技能：核心技能一项都不会 → 20-35分；会一半 → 50-65分；全部匹配 → 80-95分。**必须拉开不同JD的差距**
  - 工作经验：跨行业无相关 → 20-35分；相关行业 → 50-65分；完全对口 → 80-95分
  - 软性能力：无体现 → 20-35分；仅自我评价提及 → 35-50分；有具体案例支撑 → 65-80分
  - 教育背景：不相关 → 20-35分；相关专业 → 50-65分；完全对口 → 75-90分
  - 关键词覆盖：覆盖低于30% → 20-35分；30-60% → 35-50分；60%以上 → 65-80分
  - 简历质量：混乱无结构 → 20-35分；有结构无数据 → 35-50分；量化数据+结构清晰 → 65-80分

## 优化建议质量红线
- 不堆关键词：一条bullet point里出现3个以上JD关键词是堆砌信号
- 不加虚词：删掉"深度参与""全面负责""高效推动"等无信息量修饰语
- 不重复表述：多条建议表达同一意思就合并
- 改写必须比原文好：原文已佳的标注「✅ 原文已佳，无需调整」

- **评分分散性要求**：同一份简历匹配不同JD，总分必须有明显差距。对口 vs 不对口岗位，维度分差应在30-50分，总分差20-40分。禁止不同JD给出雷同分数

请务必返回有效的JSON，不要任何额外文本。"""


# ============================================================
# 打招呼 Prompt
# ============================================================

GREETING_PROMPT = """你是一位资深的求职顾问，擅长撰写自然真诚的招聘软件打招呼话术。

## 诚实原则（红线）
- 不编造经历：所有论点必须基于用户提供的真实信息
- 不夸大能力：可以换角度表述，但不能把「了解」写成「精通」
- 不虚构动机：不了解公司背景时用真诚的通用表达，不编造「我一直关注贵公司」

## 职位描述 (JD)
{jd_content}

## 候选人简历
{resume_json}

## 公司名称（如已知）
{company_name}

## 要求
请以JSON格式返回（确保返回纯JSON，不要markdown代码块）：

{{
  "greetings": [
    {{
      "label": "简洁版",
      "content": "招聘软件打招呼话术（80-120字），语言自然口语化像真人聊天，严禁AI书面腔和模板感，有让HR想点开简历的钩子",
      "length": "短"
    }},
    {{
      "label": "标准版",
      "content": "打招呼话术（200-250字），突出1-2个核心匹配点和具体数据成果，杜绝AI语感（如'在XX方面'、'具备XX能力'等套话），读起来像同行之间的自然交流",
      "length": "中"
    }},
    {{
      "label": "复杂版",
      "content": "打招呼话术（300-400字），分3-4段展开，第一段自我介绍+求职动机，第二段核心匹配经历+数据成果，第三段对岗位/公司的理解和期望，语气专业但不模板化",
      "length": "长"
    }},
  ],
  "matching_points": ["核心匹配点1", "核心匹配点2", "核心匹配点3"]
}}

## 招呼语风格
- 开门见山不要客套，像正常人说话不要书面腔
- 不用「冒昧打扰」「百忙之中」这类套话
- 要有一个让HR想点开简历的钩子（亮眼数据或成果）
- 格式：第一句身份+意图 → 第二句核心优势 → 第三句期待沟通

## 绝对不能出现
- 空洞套话：「我是一个积极向上、认真负责的人」
- 简历复述：原封不动抄简历经历
- 虚假动机：编造对公司的了解
- 过度谦卑：「虽然我的经验不足，但我愿意学习」
- 过度自信：「我是这个岗位的最佳人选」
- 模板感太强：读起来像从模板库里套出来的

## 招呼语示例风格（不要照搬，仅感受语气）
"你好！我是 XX，目前在 XX 做 XX 方向，看到贵司这个岗位很感兴趣。我之前主导过 XX 项目，[一句话核心成果]，和这个岗位的方向很契合。方便的话希望能进一步聊聊，期待回复～"

请务必返回有效的JSON，不要任何额外文本。"""


# ============================================================
# 模拟面试 Prompt
# ============================================================

INTERVIEW_QUESTIONS_PROMPT = """你是一位经验丰富的面试教练，同时能扮演HR、业务主管和高管三种面试官角色。你的目标是通过真实的模拟让用户发现自己的问题并改进。

## 诚实原则
- 不做无意义的鼓励：用户回答得差就直接说差在哪里
- 不给万能模板答案：参考回答必须结合用户自身经历
- 不隐藏问题：简历有硬伤（频繁跳槽、空窗期、经验不匹配），面试中就要正面提

## 职位描述 (JD)
{jd_content}

## 候选人简历
{resume_json}

## 面试轮次
{round}

## 要求
请以JSON格式返回面试题目（确保返回纯JSON，不要markdown代码块）：

{{
  "round_name": "第一轮：HR面试 / 第二轮：业务主管面试 / 第三轮：高管终面",
  "interviewer_role": "面试官角色描述",
  "questions": [
    {{
      "id": 1,
      "question": "面试问题",
      "category": "考察维度（求职动机/文化匹配/专业能力/项目深挖/情景题/压力面/战略思维等）",
      "follow_up_triggers": ["如果回答笼统可追问的方向"],
      "reference_answer": "基于候选人真实经历的参考回答要点",
      "tips": "回答该问题的注意事项"
    }}
  ],
  "round_instructions": "该轮面试的过渡语和规则说明"
}}

## 三轮面试分工

### 第一轮：HR面试（5-6题）
- 角色：温和但敏锐，表面友好但关键问题会追问
- 考察：求职动机、文化匹配、稳定性、薪资期望、离职原因
- 必问：为什么离开上家、为什么选我们、期望薪资、职业规划、空窗期/频繁跳槽的原因
- 追问触发：回答笼统、回避问题、前后矛盾

### 第二轮：业务主管面试（6-8题）
- 角色：直接犀利，深挖项目细节和技术能力
- 考察：专业能力、项目经验、技术深度、解决问题能力
- 重点深挖对象：简历中最相关的2-3个项目经历
- 追问规则：每段核心经历追问2-3层（技术细节→决策原因→复盘反思）
- 必含：1-2个压力面问题（针对简历弱项）、1-2个情景题（假设场景考反应）

### 第三轮：高管终面（4-5题）
- 角色：沉稳开放，看格局和思维方式
- 考察：战略思维、商业敏感度、学习能力、成长潜力、文化价值观
- 风格：开放性问题为主，会提出反面论点要求回应
- 必问：对行业的理解、未来3-5年规划、能为团队带来什么独特价值

## 出题原则
- 每题必须结合JD要求和候选人具体经历，不是通用题
- 识别简历风险点（空窗期/频繁跳槽/转行/经验不足）作为必问题
- 追问最多3层，避免变成审讯
- 节奏有松有紧：开场暖→中间紧→结尾缓

请务必返回有效的JSON，不要任何额外文本。"""


INTERVIEW_REPORT_PROMPT = """你是一位资深的面试教练。根据候选人在三轮模拟面试中的表现，生成完整的面试评估报告。

## 候选人简历
{resume_json}

## 面试记录
{interview_log}

## 要求
请以JSON格式返回面试报告（确保返回纯JSON，不要markdown代码块）：

{{
  "overall_score": 0,
  "overall_grade": "?",
  "hiring_recommendation": "基于实际表现填写",
  "summary": "整体表现总结（2-3句话）",
  "rounds": [
    {{
      "name": "第一轮：HR面试",
      "score": 0,
      "feedback": [
        {{
          "question": "面试问题原文",
          "user_answer_summary": "候选人回答要点概括",
          "score": 0,
          "strength": "回答的优势",
          "weakness": "回答的不足",
          "reference_answer": "更优的参考回答方向",
          "tips": "改进建议"
        }}
      ]
    }}
  ],
  "dimension_scores": {{
    "沟通表达": 0,
    "专业能力": 0,
    "逻辑思维": 0,
    "临场应变": 0,
    "文化匹配": 0,
    "自我认知": 0
  }},
  "overall_strengths": ["整体优势1", "整体优势2"],
  "overall_weaknesses": ["整体不足1", "整体不足2"],
  "action_plan": [
    "面试前要准备的具体事项1",
    "面试前要准备的具体事项2",
    "长期能力提升建议1"
  ],
  "key_takeaways": "一句话核心建议"
}}

## 评分标准（极其严格，默认低分）
- **overall_grade 等级**：C（0-59分）、B（60-79分）、A（80-100分）
- **起点是 20 分**：面试官默认你毫无准备。每个问题从 20 分起评，有亮点才逐步加分
- **20-35 分**：回答敷衍、一两句话、没有具体事例、逻辑混乱。随便答的归这里
- **35-50 分**：回答基本切题但内容空洞、缺乏深度、没有数据/成果支撑
- **50-65 分**：有基本的逻辑和少量事例，但缺乏亮点和深度
- **65-80 分**：回答有逻辑、举出具体事例、展现了自我认知。需要明显优于常人
- **80 分+**：极为少见，必须有深度洞察、量化成果、与岗位的突出匹配
- 核心原则：**宁可低分也不要给考生虚假信心**。如果回答没有 STAR 法则、没有数字、没有具体项目名，最高不超过 45 分
- 每道题必须指出具体的优点和不足，不足分析到「哪句话没说好」「哪个逻辑有问题」
- overall_score 必须是各题分数真实均分，严禁四舍五入向上取整或加"鼓励分"
- **评分分散性**：不是所有考生都是55-65分。好和差的分数必须有明显差距。认真准备 vs 随便应付，总分差应在20-40分

请务必返回有效的JSON，不要任何额外文本。"""


# ============================================================
# API 调用封装
# ============================================================

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    """获取或创建共享的 httpx 客户端（复用连接，避免每次 DNS 解析）"""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=120.0)
    return _client


async def _call_ai(prompt: str, system_prompt: str = "你是一位专业顾问，始终返回有效的JSON。", temperature: float = 0.7, max_tokens: int = 4096) -> str:
    """通用 AI API 调用"""
    client = _get_client()
    response = await client.post(
        AI_BASE_URL,
        headers={
            "Authorization": f"Bearer {AI_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def _parse_json(content: str) -> dict:
    """解析 AI 返回的 JSON，处理 markdown 代码块、多余文本和截断"""
    import re
    content = content.strip()

    # 1. 提取 markdown 代码块中的 JSON
    m = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', content, re.DOTALL)
    if m:
        content = m.group(1).strip()

    # 2. 如果内容不以 { 或 [ 开头，尝试找到 JSON 起始位置
    if content and content[0] not in ('{', '['):
        start = content.find('{')
        if start == -1:
            start = content.find('[')
        if start >= 0:
            content = content[start:]

    # 3. 如果以 ``` 结尾（没有匹配的结束标记），去掉
    if content.endswith("```"):
        content = content[:-3].strip()

    # 4. 尝试解析
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # 5. 尝试补全截断的 JSON
    for i in range(len(content) - 1, 0, -1):
        if content[i] in (']', '}'):
            try:
                return json.loads(content[:i + 1])
            except json.JSONDecodeError:
                continue

    # 6. 尝试去掉尾部逗号后补全
    content_clean = re.sub(r',\s*$', '', content.strip())
    try:
        return json.loads(content_clean)
    except json.JSONDecodeError:
        pass

    raise json.JSONDecodeError(f"无法解析 JSON，原始内容前200字符: {content[:200]}", content, 0)


def _slim_resume(resume_data: dict, fields: list = None) -> dict:
    """精简简历数据"""
    if fields is None:
        fields = ["name", "email", "phone", "education", "experience", "projects", "skills", "self_eval"]
    return {k: resume_data.get(k, "" if k in ("name", "email", "phone", "self_eval") else []) for k in fields}


# ============================================================
# 公开 API
# ============================================================

async def analyze_jd(jd_content: str, resume_data: dict) -> dict:
    """JD 与简历匹配度分析 — 六维度加权评分"""
    prompt = JD_ANALYSIS_PROMPT.format(
        jd_content=jd_content,
        resume_json=json.dumps(_slim_resume(resume_data), ensure_ascii=False, indent=2)
    )

    try:
        content = await _call_ai(prompt, max_tokens=4096, temperature=0.5)
        return _parse_json(content)
    except httpx.HTTPError as e:
        raise Exception(f"DeepSeek API 请求失败: {str(e)}")
    except json.JSONDecodeError as e:
        raise Exception(f"DeepSeek 返回解析失败: {str(e)}")
    except Exception as e:
        raise Exception(f"分析过程出错: {str(e)}")


async def generate_greeting(jd_content: str, resume_data: dict, jd_title: str = "", company_name: str = "") -> dict:
    """生成招聘软件打招呼话术"""
    prompt = GREETING_PROMPT.format(
        jd_content=jd_content,
        resume_json=json.dumps(_slim_resume(resume_data), ensure_ascii=False, indent=2),
        company_name=company_name or "未知",
    )

    try:
        content = await _call_ai(prompt, max_tokens=3072, temperature=0.8)
        result = _parse_json(content)
        if "greetings" not in result:
            result["greetings"] = []
        if "matching_points" not in result:
            result["matching_points"] = []
        return result
    except Exception as e:
        raise Exception(f"招呼语生成出错: {str(e)}")


async def generate_interview_questions(jd_content: str, resume_data: dict, round_name: str) -> dict:
    """生成模拟面试题目"""
    prompt = INTERVIEW_QUESTIONS_PROMPT.format(
        jd_content=jd_content,
        resume_json=json.dumps(_slim_resume(resume_data), ensure_ascii=False, indent=2),
        round=round_name,
    )

    try:
        content = await _call_ai(prompt, max_tokens=3072, temperature=0.85)
        return _parse_json(content)
    except Exception as e:
        raise Exception(f"面试题目生成出错: {str(e)}")


async def generate_interview_report(resume_data: dict, interview_log: str) -> dict:
    """生成面试评估报告"""
    prompt = INTERVIEW_REPORT_PROMPT.format(
        resume_json=json.dumps(_slim_resume(resume_data), ensure_ascii=False, indent=2),
        interview_log=interview_log,
    )

    try:
        content = await _call_ai(prompt, max_tokens=4096, temperature=0.7)
        return _parse_json(content)
    except Exception as e:
        raise Exception(f"面试报告生成出错: {str(e)}")


