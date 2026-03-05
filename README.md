# 简历解析与匹配系统

## 1. 项目说明
本项目是一个面向 HR 与技术面试官的智能简历解析与评估 Agent 系统。系统能够自动读取多格式的真实简历文件（支持 `txt`、`md`、`pdf` 以及排版复杂的 `docx`），提取出精准、结构化的 JSON 数据，并支持输入岗位要求与对应候选人进行匹配打分，输出匹配度及优缺点评估。

核心能力：
- **多格式输入，精准解析**：无需手动复制，直接批量读取多格式简历，兼容存在复杂表格或特殊排版的 Word 简历模板。
- **结构化 JSON 输出**：将非结构化文档直接映射为标准 JSON 数据格式，不遗漏任何相关长文本经历。
- **智能化人岗匹配**：基于解析结果及给定的岗位 JD，利用大模型自动推导计算匹配分数并生成建议。

## 2. 技术选型及理由

- **大语言模型 API (Qwen / DashScope)**
  - **选型**：使用通义千问 `qwen-max` 大语言模型进行强制结构化提取与 JD 匹配。
  - **理由**：Qwen 在中文简历和技术栈的语境理解上表现优异，依托 `json_object` 约束和优化的 Prompt 模板，能够极大提升拆分、归纳工作经历数组对象准确率，性价比高，易于扩展。
- **OCR 扫描识别 (RapidOCR)**
  - **选型**：使用离线免费的 `rapidocr_onnxruntime` 替代云端付费 OCR 或开源体量较大的模型。
  - **理由**：部署轻量灵活，无隐私数据上传风险，能够精确识别截取混合字体。
- **复杂 Word 简历格式处理 (pywin32 + PyMuPDF)**
  - **选型**：通过 `win32com.client` 唤起本地操作系统 WPS Office 引擎，转化为原生无损格式的临时 `pdf`，并用 `PyMuPDF (fitz)` 将其切片后传入 OCR 流水线。
  - **理由**：传统的 `python-docx` 无法解析由于文本框、特殊表格形状组成的花哨简历模板，提取时常会出现信息重叠或丢失的问题。通过操作系统的本地转换，100% 保留物理排版并辅以 OCR 重建，实现了目前最高精度的解析方案。
- **数据结构校验 (Pydantic)**
  - **选型**：在解析与请求流程中整合 `pydantic` 做对象管理与拦截。
  - **理由**：保证即使大模型出现字段类型偏移时也能兜底验证，统一上下游的数据流的一致性。

## 3. 安装和运行步骤

### 3.1 环境要求
- Python 3.10+
- 操作系统：Windows（项目中为了处理复杂 `.docx` 格式，使用了 `win32com` 接口驱动原生环境）
- 第三方依赖：请确保本机已安装 **WPS Office** 或 **Microsoft Word**，以便系统在遇到复杂的 Word 文档时能够进行无损转换。

### 3.2 安装依赖
```bash
pip install -r requirements.txt
```

### 3.3 配置环境变量
复制 `.env.example` 重命名为 `.env` 并填写对应的信息：
```env
DASHSCOPE_API_KEY=your_dashscope_api_key_here
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen-max
```

### 3.4 准备数据
将需要解析的简历（支持 `.md`, `.txt`, `.pdf`, `.docx`）放入 `data/input_resumes/` 目录下。

### 3.5 运行程序
#### 默认执行全量解析并发起匹配打分：
```bash
python main.py --jd data/jd/jd.txt --input-dir data/input_resumes/ --output-dir data/outputs/
```
*(如果只测试默认目录的文件，可以直接使用 `python main.py --jd data/jd/jd.txt`，将自动读取缺省的目录配参)*

执行完毕后，所有提取以及比对后的结构解析 `.json` 报告将会默认汇总并存储在 `data/outputs/`。

## 4. 设计思路说明

整体系统架构设计分为三个阶段：
1. **多模态文件读取**：
   - 针对不同格式采用不同读取形式。`*.md / *.txt` 采用纯文本直接提取。
   - `*.pdf` 交由 `pymupdf` 按高分辨率渲染成图片后转入 `RapidOCR`，防止简历造假隐藏字以及排版解析混乱。
   - `*.docx` 为了抗住任何花式模板，会开启隐式 Win32 COM 进程将其转化为高质量暂存 PDF，紧接着复用上述 OCR 流程。防止出现使用`python-docx`造成对复杂word文件读取失败的bug。
2. **结构化生成层**：
   - 设计了一套 System Prompt，强迫大模型照抄而非压缩、修改简历内容，并精确对齐到 `candidate`、`work_experience`、`projects` 这三类核心 JSON 指标数组中。
3. **推理评估层**：
   - 读取给定的 JD及阶段二骤生成的候选人精简结构 JSON。
   - 在严格的 Prompt 分值引导下执行上下文推理与评估，输出求职者整体技术匹配分(0-100)，梳理“核心优势”，诊断可能的“风险点与劣势”。

## 5. 已知局限和未来改进方向

**局限**
- **依赖windows运行环境**：为实现复杂格式的纯粹解析，目前 `.docx` 模块强耦合 Windows 系统下的 `pywin32` 接口及本机 Office 应用程序，这意味着在 Docker 等纯 Linux 容器中直接支持 Word 极为受限。

**未来改进方向**
- **支持其他操作系统**：剥离 Windows 原生限制，将项目彻底 Docker 化做到真正的全平台部署不受限。
- **使用本地部署LLM**：针对需保护面试者隐私的情境，使用基于 Ollama / vLLM 挂载的本地 LLM 模型，阻断隐私数据泄露的顾虑。
- **引入 UI 面板**：集成 Streamlit 或 Gradio，把当前终端界面的 Agent 包装成 Web 版本，增加拖拽、导出报告或“图谱仪表盘”，增强全业务交互能力。
