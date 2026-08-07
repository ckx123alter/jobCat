"""
DOCX 简历解析引擎
支持 CV中文.docx 格式，自动识别并提取结构化字段
"""
import re
import os


def parse_docx(file_path: str) -> dict:
    """解析 DOCX 文件，返回结构化简历数据"""
    try:
        from docx import Document
    except ImportError:
        raise ImportError("请安装 python-docx: pip install python-docx")

    doc = Document(file_path)

    # 提取所有段落文本（保留原始顺序）
    paragraphs = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            # 将 tab 替换为 4 个空格，统一空白字符处理
            text = text.replace('\t', '    ')
            paragraphs.append(text)

    # 也读取表格中的文本
    for table in doc.tables:
        for row in table.rows:
            row_texts = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_texts.append(cell_text)
            if row_texts:
                paragraphs.append(" | ".join(row_texts))

    full_text = "\n".join(paragraphs)

    # 找到各区块的边界
    sections = _find_sections(paragraphs)

    # 解析各个字段
    result = {
        "name": _extract_name(paragraphs),
        "email": _extract_email(full_text),
        "phone": _extract_phone(full_text),
        "education": _extract_education(sections, paragraphs),
        "experience": _extract_experience(sections, paragraphs),
        "projects": _extract_projects(sections, paragraphs),
        "skills": _extract_skills(sections, paragraphs),
        "self_eval": _extract_self_eval(sections, paragraphs),
        "raw_text": full_text,
    }

    return result


def _find_sections(paragraphs: list[str]) -> dict:
    """找到各区块的起止索引"""
    section_keywords = {
        "education": ["教育背景", "教育经历", "学历"],
        "projects": ["项目经历", "项目经验"],
        "internship": ["实习经历"],
        "work": ["工作经历", "工作经验"],
        "skills": ["技能", "专业技能", "技术栈", "编程能力"],
        "self_eval": ["自我评价", "个人评价", "自我介绍", "关于我", "综合评价"],
    }

    sections = {}
    for i, p in enumerate(paragraphs):
        p_clean = p.replace(" ", "").replace("　", "")
        for section_name, keywords in section_keywords.items():
            for kw in keywords:
                if p_clean.startswith(kw) and len(p_clean) <= 10:
                    sections[section_name] = i
                    break

    return sections


def _extract_name(paragraphs: list[str]) -> str:
    """提取姓名（通常在首行）"""
    for p in paragraphs[:3]:
        cleaned = re.sub(r'邮箱[：:].*', '', p)
        cleaned = re.sub(r'手机[：:].*', '', cleaned)
        cleaned = re.sub(r'电话[：:].*', '', cleaned)
        cleaned = re.sub(r'[\w.+-]+@[\w-]+\.[\w.-]+', '', cleaned)
        cleaned = re.sub(r'[\d\s\-()+（）]+', '', cleaned)
        cleaned = cleaned.strip().strip('|').strip()
        if cleaned and len(cleaned) <= 10 and not any(kw in cleaned for kw in ['简历', '个人', 'CV', 'RESUME']):
            return cleaned
    return ""


def _extract_email(text: str) -> str:
    """提取邮箱"""
    match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    return match.group(0) if match else ""


def _extract_phone(text: str) -> str:
    """提取手机号"""
    match = re.search(r'(?:86[）)]?\s*)?(1[3-9]\d{9})', text)
    if match:
        return match.group(1)
    match = re.search(r'(?:852[）)]?\s*)?(\d{8})', text)
    if match:
        return match.group(1)
    match = re.search(r'[\d\s\-()+]{7,20}', text)
    if match:
        return match.group(0).strip()
    return ""


def _collapse_whitespace(text: str) -> str:
    """将连续多个空格压缩为单个分隔符"""
    return re.sub(r'\s{2,}', '  |  ', text)


def _parse_school_line(line: str) -> dict:
    """
    解析学校行，格式如:
    "香港城市大学（qs50院校），计算机学院，计算机科学与技术     硕士"
    "东华大学（211工程院校），信息科学与技术学院，自动化（卓越班）     本科"
    """
    info = {"school": "", "major": "", "degree": ""}

    # 用多个空格分割
    parts = re.split(r'\s{2,}', line)
    main_part = parts[0].strip() if parts else line
    rest = parts[1].strip() if len(parts) > 1 else ""

    # 从 main_part 中提取学校、学院、专业
    # 格式: 学校名（备注），学院名，专业名
    comma_parts = [p.strip() for p in main_part.split('，')]
    # 也尝试英文逗号
    if len(comma_parts) == 1:
        comma_parts = [p.strip() for p in main_part.split(',')]

    if comma_parts:
        info["school"] = comma_parts[0].strip()
        # 去掉学校名中的括号备注用于显示
        # 保留完整名称

    if len(comma_parts) >= 3:
        info["major"] = comma_parts[2].strip()
    elif len(comma_parts) >= 2 and ('学院' in comma_parts[1] or '系' in comma_parts[1]):
        info["major"] = comma_parts[-1].strip()

    # 学位在 rest 中
    if rest:
        degree_match = re.search(r'(学士|硕士|博士|本科|研究生|MBA|Ph\.?D|Master|Bachelor)', rest, re.I)
        if degree_match:
            info["degree"] = degree_match.group(1).strip()

    # 如果学位不在 rest 中，检查 main_part
    if not info["degree"]:
        degree_match = re.search(r'(学士|硕士|博士|本科|研究生|MBA|Ph\.?D|Master|Bachelor)', main_part, re.I)
        if degree_match:
            info["degree"] = degree_match.group(1).strip()

    return info


def _parse_location_date(line: str) -> tuple:
    """解析 地点 + 日期 行，如 '中国，香港     2025.9-2027.6'"""
    location = ""
    duration = ""

    # 用多个空格分割
    parts = re.split(r'\s{2,}', line)
    if parts:
        first = parts[0].strip()
        # 检查是否像地点
        if re.search(r'[省市国区]$|^中国|^香港|^上海|^北京|^深圳|^广州|^杭州|^成都|^武汉|^南京', first):
            location = first
        if len(parts) > 1:
            duration = parts[-1].strip()
        # 也可能用单个空格分隔
        if not duration:
            dur_match = re.search(r'(\d{4}\.\d{1,2}\s*[-–—至到]\s*(?:\d{4}\.\d{1,2}|至今|现在|目前))', line)
            if dur_match:
                duration = dur_match.group(1)
                location = line[:dur_match.start()].strip()

    # 清理 location
    location = re.sub(r'\s+', '', location)

    return location, duration


def _is_date_line(line: str) -> bool:
    """判断是否是日期行"""
    return bool(re.search(r'\d{4}\.\d{1,2}\s*[-–—至到]\s*(?:\d{4}\.\d{1,2}|至今|现在|目前)', line))


def _is_entry_title(line: str) -> bool:
    """
    判断是否是条目标题（公司名、项目名等）
    规则：行中包含日期，或者行以特定模式开头
    """
    # 有日期 → 很可能是标题行
    if _is_date_line(line):
        return True

    # 匹配公司名
    if re.search(r'(?:公司|集团|科技|有限|股份|工作室|事务所|银行|医院|政府|工厂)$', line):
        return True

    return False


def _extract_education(sections: dict, paragraphs: list[str]) -> list[dict]:
    """提取教育经历"""
    educations = []
    edu_start = sections.get("education")
    if edu_start is None:
        return educations

    # 找到教育区块的结束位置
    edu_end = len(paragraphs)
    for key in ["projects", "internship", "work", "skills", "self_eval"]:
        if key in sections and sections[key] > edu_start:
            edu_end = min(edu_end, sections[key])

    edu_paras = paragraphs[edu_start + 1:edu_end]

    current_edu = None
    for p in edu_paras:
        # 跳过课程行（单独处理）
        course_match = re.match(r'^(专业课程|主修课程|课程)[：:]\s*(.+)', p)
        if course_match and current_edu:
            current_edu["courses"] = course_match.group(2).strip()
            continue

        # 检查是否是学校行
        if re.search(r'(?:大学|学院|学校|University|College)', p):
            if current_edu:
                educations.append(current_edu)

            info = _parse_school_line(p)
            current_edu = {
                "school": info["school"],
                "major": info["major"],
                "degree": info["degree"],
                "location": "",
                "duration": "",
                "courses": "",
            }
            continue

        # 地点+日期行
        if current_edu and _is_date_line(p):
            loc, dur = _parse_location_date(p)
            current_edu["location"] = loc
            current_edu["duration"] = dur
            continue

    if current_edu:
        educations.append(current_edu)

    return educations


def _extract_experience(sections: dict, paragraphs: list[str]) -> list[dict]:
    """提取工作/实习经历"""
    experiences = []

    # 先处理实习经历
    internship_start = sections.get("internship")
    work_start = sections.get("work")

    # 实习经历
    if internship_start is not None:
        end = work_start if work_start and work_start > internship_start else len(paragraphs)
        for key in ["projects", "skills", "self_eval"]:
            if key in sections and sections[key] > internship_start:
                end = min(end, sections[key])
        exp_paras = paragraphs[internship_start + 1:end]
        exps = _parse_experience_entries(exp_paras, "实习")
        experiences.extend(exps)

    # 工作经历
    if work_start is not None:
        end = len(paragraphs)
        for key in ["projects", "skills", "self_eval"]:
            if key in sections and sections[key] > work_start:
                end = min(end, sections[key])
        exp_paras = paragraphs[work_start + 1:end]
        exps = _parse_experience_entries(exp_paras, "工作")
        experiences.extend(exps)

    return experiences


def _parse_experience_entries(paras: list[str], exp_type: str) -> list[dict]:
    """解析经历条目"""
    entries = []
    current = None

    # 公司名关键词
    COMPANY_RX = r'(?:公司|集团|科技|有限|股份|工作室|事务所|银行|医院|政府|工厂|企业|中心)'

    i = 0
    while i < len(paras):
        p = paras[i]

        # 检测公司名行: 公司名 + 空白 + 职位（空白可能是一个tab或多个空格）
        company_match = re.search(r'(.{2,40}' + COMPANY_RX + r')\s+(.+)', p)
        if not company_match:
            # 可能只有公司名没有职位
            company_match = re.search(r'(.{2,40}' + COMPANY_RX + r')\s*$', p)
            if company_match:
                if current:
                    entries.append(current)
                current = {
                    "company": company_match.group(1).strip(),
                    "title": "",
                    "location": "",
                    "duration": "",
                    "description": [],
                    "type": exp_type,
                }
                i += 1
                continue

        if company_match:
            if current:
                entries.append(current)
            title = company_match.group(2).strip() if company_match.lastindex and company_match.lastindex >= 2 else ""
            current = {
                "company": company_match.group(1).strip(),
                "title": title,
                "location": "",
                "duration": "",
                "description": [],
                "type": exp_type,
            }
            i += 1
            continue

        # 地点+日期行
        if current and _is_date_line(p):
            loc, dur = _parse_location_date(p)
            if loc:
                current["location"] = loc
            if dur:
                current["duration"] = dur
            i += 1
            continue

        # 如果当前有 active 条目，添加为描述
        if current:
            current["description"].append(p)
        else:
            # 没有当前条目且不匹配公司名，可能是没有明确公司关键词的组织
            # 尝试检测潜在的机构名
            if re.search(r'[一-鿿]{2,20}(?:科技|技术|网络|信息|数据|软件|大学|学院|研究所)', p):
                current = {
                    "company": p.strip(),
                    "title": "",
                    "location": "",
                    "duration": "",
                    "description": [],
                    "type": exp_type,
                }

        i += 1

    if current:
        entries.append(current)

    return entries


def _extract_projects(sections: dict, paragraphs: list[str]) -> list[dict]:
    """提取项目经历"""
    projects = []
    proj_start = sections.get("projects")
    if proj_start is None:
        return projects

    # 找到项目区块的结束位置
    proj_end = len(paragraphs)
    for key in ["internship", "work", "skills", "self_eval"]:
        if key in sections and sections[key] > proj_start:
            proj_end = min(proj_end, sections[key])

    proj_paras = paragraphs[proj_start + 1:proj_end]

    current = None
    pending_name = None  # 上一行可能是项目名
    i = 0
    while i < len(proj_paras):
        p = proj_paras[i]

        has_date = _is_date_line(p)
        has_whitespace_sep = bool(re.search(r'\s{2,}', p))

        # 判断这一行是否是 "角色+日期" 行（前面可能有 pending 的项目名）
        is_role_date_line = has_date and (
            not re.search(r'(?:系统|平台|方案|Agent|识别|应用|开发)', p) or
            re.search(r'(毕业论文|项目设计|项目负责|核心开发|独立开发|团队负责)', p)
        )

        # 如果上一行是 pending 的项目名，这一行是角色+日期
        if pending_name and is_role_date_line:
            current = {
                "name": pending_name,
                "role": "",
                "duration": "",
                "description": [],
            }
            parts = re.split(r'\s{2,}', p)
            for part in parts:
                part = part.strip()
                if _is_date_line(part):
                    current["duration"] = part
                elif len(part) < 15:
                    current["role"] = part
            pending_name = None
            i += 1
            continue

        # 检查是否是新的项目标题行
        # 行中有日期，且看起来像项目名
        is_title_with_date = has_date and re.search(
            r'(?:基于|系统|平台|方案|Agent|识别|应用|开发|设计|实现|网络|模型|算法)',
            p
        )
        # 或者没有日期，但看起来像项目名（以"基于"开头，或有技术关键词）
        is_title_no_date = not has_date and (
            p.startswith('基于') or
            (len(p) < 60 and re.search(
                r'(?:系统|平台|方案|Agent|识别|应用|开发|设计)$', p
            ))
        )

        if is_title_with_date:
            # 这是一个完整的项目标题行（名称+角色+日期）
            if current and current.get("name"):
                projects.append(current)

            current = {
                "name": "",
                "role": "",
                "duration": "",
                "description": [],
            }

            parts = re.split(r'\s{2,}', p)
            current["name"] = parts[0].strip()
            for part in parts[1:]:
                part = part.strip()
                if _is_date_line(part):
                    current["duration"] = part
                elif re.search(r'(毕业论文|项目设计|项目负责|核心开发|独立开发|团队负责)', part):
                    current["role"] = part
                elif len(part) < 15 and not re.match(r'^[\d.,\s]+$', part):
                    current["role"] = part

            pending_name = None
            i += 1
            continue

        if is_title_no_date:
            # 可能是项目名，下一行可能是角色+日期
            if current and current.get("name") and len(current.get("description", [])) > 0:
                projects.append(current)
                current = None
            pending_name = p
            i += 1
            continue

        # 描述行
        if current:
            current["description"].append(p)
        elif pending_name:
            # pending name 后面跟着的不是角色日期行，那 pending_name 可能是描述
            # 把 pending_name 当作项目名开始一个新项目
            current = {
                "name": pending_name,
                "role": "",
                "duration": "",
                "description": [p],
            }
            pending_name = None
        elif len(p) > 10:
            current = {
                "name": p[:60],
                "role": "",
                "duration": "",
                "description": [p],
            }

        i += 1

    # 处理最后的 pending_name
    if pending_name and not current:
        current = {
            "name": pending_name,
            "role": "",
            "duration": "",
            "description": [],
        }

    if current and current.get("name"):
        projects.append(current)

    # 后处理：合并过短的项目条目
    merged = []
    for proj in projects:
        if proj["description"]:
            # 检查是否有隐含的日期信息
            for desc in proj["description"]:
                dur_match = re.search(r'(\d{4}\.\d{1,2}\s*[-–—至到]\s*\d{4}\.\d{1,2})', desc)
                if dur_match and not proj["duration"]:
                    proj["duration"] = dur_match.group(1)
        merged.append(proj)

    return merged


def _extract_skills(sections: dict, paragraphs: list[str]) -> list[str]:
    """提取技能"""
    skills = []
    skill_start = sections.get("skills")
    if skill_start is None:
        return skills

    # 找到技能区块的结束位置
    skill_end = len(paragraphs)
    for key in ["self_eval"]:
        if key in sections and sections[key] > skill_start:
            skill_end = min(skill_end, sections[key])

    skill_paras = paragraphs[skill_start + 1:skill_end]

    for p in skill_paras:
        if len(p) < 3:
            continue
        # 去掉 "语言：", "编程能力：" 等标签前缀
        cleaned = re.sub(r'^[^：:]+[：:]\s*', '', p)
        # 按分隔符拆分
        parts = re.split(r'[，,、;；]', cleaned)
        for part in parts:
            part = part.strip()
            # 过滤太短或像标签前缀的
            if part and len(part) >= 2 and len(part) < 50:
                # 再去掉残留的标签前缀
                part = re.sub(r'^[^：:]+[：:]\s*', '', part).strip()
                if part and not re.match(r'^(语言|编程|技能|工具|框架|数据库)$', part):
                    skills.append(part)

    return skills


def _extract_self_eval(sections: dict, paragraphs: list[str]) -> str:
    """提取自我评价"""
    eval_start = sections.get("self_eval")
    if eval_start is None:
        return ""

    eval_paras = paragraphs[eval_start + 1:]
    eval_lines = []
    for p in eval_paras:
        # 遇到下一个区块就停止
        if re.match(r'^(教育背景|教育经历|项目经历|实习经历|工作经历|技能|证书|获奖|语言|联系方式)', p):
            break
        if len(p) > 5:
            eval_lines.append(p)

    return "\n".join(eval_lines)


def auto_match_template(parsed_data: dict) -> int:
    """根据解析数据自动推荐模板"""
    full_text = parsed_data.get("raw_text", "")

    tech_keywords = ["Python", "Java", "AI", "机器学习", "深度学习", "前端", "后端", "全栈",
                     "算法", "数据", "API", "LLM", "Agent", "RAG", "FastAPI", "Flask", "SQL"]
    design_keywords = ["设计", "UI", "UX", "Figma", "Sketch", "创意", "视觉", "Photoshop"]

    tech_score = sum(1 for kw in tech_keywords if kw.lower() in full_text.lower())
    design_score = sum(1 for kw in design_keywords if kw.lower() in full_text.lower())

    if design_score > tech_score and design_score >= 3:
        return 6  # Elegant 优雅对称
    elif tech_score >= 5:
        return 3  # Sidebar Navy 深蓝双栏（技术密集推荐）
    elif tech_score >= 3:
        return 2  # Minimal 极简主义
    else:
        return 1  # Editorial 杂志编辑风


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        try:
            result = parse_docx(sys.argv[1])
        except Exception as e:
            print(f"解析失败: {e}")
            sys.exit(1)
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parsed_result.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print("Name:", result.get('name'))
        print("Email:", result.get('email'))
        print("Phone:", result.get('phone'))
        print("Education:", len(result.get('education', [])), "entries")
        print("Experience:", len(result.get('experience', [])), "entries")
        print("Projects:", len(result.get('projects', [])), "entries")
        print("Skills:", len(result.get('skills', [])), "entries")
        print("SelfEval length:", len(result.get('self_eval', '')))
        print("Template:", auto_match_template(result))
