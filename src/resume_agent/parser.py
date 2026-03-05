import re
import ast
from .schemas import ResumeStructured
from .llm_client import LLMClient
from .pydantic_compat import model_validate_compat


SYSTEM_PROMPT = """
# Role
你是一位拥有资深经验的技术招聘专家。你的任务是从候选人简历原文中提取结构化的关键信息，严格采用JSON格式返回。

# 注意事项与提取规则（极其重要！）
1. **真实无损提取**：必须从简历内容中提取真实的原文信息，不得凭空捏造。
2. **完整的工作经历枚举**：简历中通常包含多段独立的工作经历。你必须在 `work_experience` 数组中为每一个公司/项目生成一个独立的对象（Object）。绝对不可遗漏任何一段工作经历，也绝不可将多段不同公司或时间段的经历合并或压缩成一个片段！
3. **保留长文本与列表**：对于“工作职责”、“工作业绩”、“项目描述”等字段，请直接**原样提取整段句子或完整的列表点**，千万不要将其概括或缩写。遇到多条职责/业绩时，将其分片为字符串数组。
4. **空值处理**：提取信息缺失时，一律用空字符串("")、空列表([])或null。

# 输出结构要求
必须输出合法的 JSON 对象。禁止输出除 JSON 以外的任何分析文字或 Markdown 代码块标识符。严格按照以下关键字段（允许没有的字段为空）：

{
  "candidate": {
    "name": "string",
    "phone": "string",
    "email": "string",
    "location": "string",
    "total_years_experience": 0.0
  },
  "summary": "string",
  "skills": ["string"],
  "education": [
    {
      "school": "string",
      "degree": "string",
      "major": "string",
      "start_date": "string",
      "end_date": "string"
    }
  ],
  "work_experience": [
    {
      "company": "string",
      "title": "string",
      "start_date": "string",
      "end_date": "string",
      "responsibilities": ["string"],
      "achievements": ["string"]
    }
  ],
  "projects": [
    {
      "name": "string",
      "role": "string",
      "tech_stack": ["string"],
      "description": "string",
      "highlights": ["string"]
    }
  ],
  "certifications": ["string"],
  "languages": ["string"]
}
""".strip()

# 数据清洗和类型归一化。无论你传入什么类型的数据，确保稳定地返回一个完全由非空字符串组成的列表
def _to_str_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if value is None:
        return []
    text = str(value).strip()
    return [text] if text else []

# 对电话号码进行清洗，提取纯数字
def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 13 and digits.startswith("86"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("1"):
        return digits
    return ""

# 当LLM解析结果缺失关键信息时，使用正则表达式从原文中尝试提取姓名、手机号和邮箱等基本信息。
def _extract_candidate_fallback(text: str, source_name: str = "") -> dict:
    phone_match = re.search(r"(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}", text)
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}", text)

    name = ""
    if source_name:
        stem = source_name.rsplit(".", 1)[0]
        candidate_name = re.split(r"[-_\s]", stem)[0].strip()
        if re.fullmatch(r"[\u4e00-\u9fa5]{2,6}|[A-Za-z][A-Za-z\s]{1,30}", candidate_name):
            name = candidate_name

    if not name:
        for line in text.splitlines()[:8]:
            line = line.strip()
            m = re.search(r"[\u4e00-\u9fa5]{2,4}", line)
            if m:
                name = m.group(0)
                break

    return {
        "name": name,
        "phone": _normalize_phone(phone_match.group(0)) if phone_match else "",
        "email": email_match.group(0) if email_match else "",
    }

# 将这些不同格式的输入统一转换为一个干净的字符串列表，并去重。
def _normalize_skills(value) -> list[str]:
    raw_items = _to_str_list(value)
    result: list[str] = []
    for item in raw_items:
        text = item.strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                parsed = ast.literal_eval(text)
            except (ValueError, SyntaxError):
                parsed = None
            if isinstance(parsed, dict):
                for v in parsed.values():
                    if isinstance(v, list):
                        result.extend(_to_str_list(v))
                    else:
                        result.extend(_to_str_list(v))
                continue
        result.append(text)

    uniq = []
    seen = set()
    for skill in result:
        key = skill.lower()
        if key in seen:
            continue
        seen.add(key)
        uniq.append(skill)
    return uniq

# 将LLM返回的原始数据进行清洗和规范化，确保最终输出的结构化简历数据符合预期的格式和类型要求。
def _to_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "；".join(str(item).strip() for item in value if str(item).strip())
    return str(value).strip()

# 对于工作经历和项目经历等复杂字段，确保每一段经历都被独立提取为一个对象，并且其中的职责、业绩、技术栈等信息都被完整保留为字符串或字符串列表，而不是被概括或丢失细节。
def _normalize_resume_data(data: dict) -> dict:
    if not isinstance(data, dict):
        data = {}

    candidate = data.get("candidate")
    if not isinstance(candidate, dict):
        candidate = {}

    projects = data.get("projects")
    normalized_projects = []
    if isinstance(projects, list):
        for item in projects:
            if not isinstance(item, dict):
                continue
            normalized_projects.append(
                {
                    "name": _to_text(item.get("name")),
                    "role": _to_text(item.get("role")),
                    "tech_stack": _to_str_list(item.get("tech_stack")),
                    "description": _to_text(item.get("description")),
                    "highlights": _to_str_list(item.get("highlights")),
                }
            )

    work_experience = data.get("work_experience")
    normalized_work_experience = []
    if isinstance(work_experience, list):
        for item in work_experience:
            if not isinstance(item, dict):
                continue
            normalized_work_experience.append(
                {
                    "company": _to_text(item.get("company")),
                    "title": _to_text(item.get("title")),
                    "start_date": _to_text(item.get("start_date")),
                    "end_date": _to_text(item.get("end_date")),
                    "responsibilities": _to_str_list(item.get("responsibilities")),
                    "achievements": _to_str_list(item.get("achievements")),
                }
            )

    return {
        "candidate": {
            "name": _to_text(candidate.get("name")),
            "phone": _to_text(candidate.get("phone")),
            "email": _to_text(candidate.get("email")),
            "location": _to_text(candidate.get("location")),
            "total_years_experience": candidate.get("total_years_experience"),
        },
        "skills": _normalize_skills(data.get("skills")),
        "education": data.get("education") if isinstance(data.get("education"), list) else [],
        "work_experience": normalized_work_experience,
        "projects": normalized_projects,
        "certifications": _to_str_list(data.get("certifications")),
        "languages": _to_str_list(data.get("languages")),
        "summary": _to_text(data.get("summary")),
    }


def _apply_candidate_fallback(data: dict, text: str, source_name: str = "") -> dict:
    fallback = _extract_candidate_fallback(text, source_name)
    candidate = data.get("candidate", {})
    if not candidate.get("name"):
        candidate["name"] = fallback["name"]
    if not candidate.get("phone"):
        candidate["phone"] = fallback["phone"]
    if not candidate.get("email"):
        candidate["email"] = fallback["email"]

    # 清洗手机号格式，避免返回带空格或短横线。
    candidate["phone"] = _normalize_phone(candidate.get("phone", ""))
    data["candidate"] = candidate
    return data


def parse_resume(text: str, llm_client: LLMClient | None = None, source_name: str = "") -> ResumeStructured:
    if llm_client is None:
        raise ValueError("llm_client 不能为空，必须提供真实的大语言模型客户端进行解析")

    user_prompt = f"""
请解析以下简历内容，并全部以 json 格式输出：
---简历开始---
{text}
---简历结束---
请确保返回标准的 json 字符串。
""".strip()
    data = llm_client.complete_json(SYSTEM_PROMPT, user_prompt)
    data = _normalize_resume_data(data)
    data = _apply_candidate_fallback(data, text, source_name)
    return model_validate_compat(ResumeStructured, data)
