import argparse
from pathlib import Path

from .config import load_settings
from .file_loader import read_resume_text, SUPPORTED_EXTENSIONS
from .llm_client import LLMClient
from .matcher import match_resume
from .parser import parse_resume
from .schemas import ParseOutput
from .pydantic_compat import model_dump_json_compat


def _build_llm_client():
    settings = load_settings()
    if not settings.qwen_api_key:
        raise ValueError("未检测到 DASHSCOPE_API_KEY（或 QWEN_API_KEY）。请配置环境变量运行。")
    return LLMClient(settings)


def run_batch(input_dir: Path, output_dir: Path, jd_path: Path | None):
    output_dir.mkdir(parents=True, exist_ok=True)
    llm_client = _build_llm_client()#示例化LLM
    jd_text = jd_path.read_text(encoding="utf-8") if jd_path else None

    files = [
        p for p in input_dir.iterdir() 
        if p.suffix.lower() in SUPPORTED_EXTENSIONS and not p.name.startswith("~$")
    ]
    if not files:
        print(f"输入目录无可解析简历文件: {input_dir}")
        return

    for file_path in files:
        try:
            text = read_resume_text(file_path)
            parsed = parse_resume(text, llm_client, source_name=file_path.name)
            match_result = match_resume(parsed, jd_text, llm_client) if jd_text else None

            output = ParseOutput(
                source_file=file_path.name,
                parsed=parsed,
                job_match=match_result,
            )
            out_path = output_dir / f"{file_path.stem}.parsed.json"
            out_path.write_text(model_dump_json_compat(output, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"已输出: {out_path}")
        except Exception as exc:
            print(f"跳过文件 {file_path.name}: {exc}")


def main():
    parser = argparse.ArgumentParser(description="Resume Parsing Agent")
    parser.add_argument("--input-dir", default="data/input_resumes", help="简历输入目录")
    parser.add_argument("--output-dir", default="data/outputs", help="解析结果输出目录")
    parser.add_argument("--jd", default="", help="岗位JD文件路径（txt/md）")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    jd_path = Path(args.jd) if args.jd else None

    if not input_dir.exists():
        raise FileNotFoundError(f"输入目录不存在: {input_dir}")
    if jd_path and not jd_path.exists():
        raise FileNotFoundError(f"JD 文件不存在: {jd_path}")

    run_batch(input_dir, output_dir, jd_path)


if __name__ == "__main__":
    main()
