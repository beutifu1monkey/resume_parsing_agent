from .schemas import MatchResult, ResumeStructured
from .llm_client import LLMClient
from .pydantic_compat import model_dump_json_compat, model_validate_compat


MATCH_SYSTEM_PROMPT = """
# Role
你是一位拥有 10 年经验的资深技术招聘专家（Senior Technical Recruiter）。你擅长从简历中提取关键信息，并能结合职位描述（JD）对候选人进行深度画像分析。
输出字段：score(0-100), verdict(strong_match|medium_match|weak_match), strengths(list), risks(list), suggestion(str)
""".strip()


def match_resume(parsed: ResumeStructured, jd_text: str, llm_client: LLMClient | None = None) -> MatchResult:
    if llm_client is None:
        raise ValueError("llm_client 不能为空，必须提供真实的大语言模型客户端进行匹配评估")

    data = llm_client.complete_json(
        MATCH_SYSTEM_PROMPT,
        f"候选人简历结构化数据:\n{model_dump_json_compat(parsed, ensure_ascii=False)}\n\n岗位描述:\n{jd_text}\n\n请严格返回 json 格式的评估结果。",
    )
    return model_validate_compat(MatchResult, data)
