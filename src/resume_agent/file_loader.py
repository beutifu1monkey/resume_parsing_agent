from pathlib import Path
import io


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}


def _read_pdf_text_via_ocr(path: Path) -> str:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise RuntimeError("PDF OCR 需要安装依赖: pymupdf") from exc

    try:
        import numpy as np
        from PIL import Image
        from rapidocr_onnxruntime import RapidOCR
    except ModuleNotFoundError as exc:
        raise RuntimeError("PDF OCR 需要安装依赖: rapidocr-onnxruntime, pillow, numpy") from exc

    engine = RapidOCR()
    doc = fitz.open(str(path))
    chunks: list[str] = []

    for page in doc:
        # 渲染页面为位图后做OCR，避免依赖PDF文本层编码质量。
        pix = page.get_pixmap(dpi=220, alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        arr = np.array(image)
        ocr_result, _ = engine(arr)

        if not ocr_result:
            continue

        for item in ocr_result:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                text = str(item[1]).strip()
                if text:
                    chunks.append(text)

    doc.close()
    return "\n".join(chunks).strip()


def read_resume_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"不支持的文件格式: {ext}")

    if ext in {".txt", ".md"}:
        return path.read_text(encoding="utf-8")

    if ext == ".pdf":
        return _read_pdf_text_via_ocr(path)

    if ext == ".docx":
        try:
            import win32com.client
            import tempfile
            import os
        except ModuleNotFoundError as exc:
            raise RuntimeError("将 DOCX 转为 PDF 需要安装依赖: pywin32") from exc

        # 创建一个临时 PDF 文件路径
        tmp_fd, tmp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(tmp_fd)

        app = None
        try:
            print(f"正在启动办公软件组件将 {path.name} 转换为 PDF...")
            # 优先尝试唤起 WPS，如果失败再退而求其次找 Microsoft Word
            try:
                app = win32com.client.Dispatch("KWPS.Application")
            except Exception:
                app = win32com.client.Dispatch("Word.Application")
                
            app.Visible = False
            doc = app.Documents.Open(str(path.resolve()))
            
            # 使用 17 (wdExportFormatPDF) 代表导出为 PDF 格式
            doc.ExportAsFixedFormat(tmp_pdf_path, 17)
            doc.Close()
            
            print(f"[{path.name}] PDF 转换成功，进入 OCR 解析流水线...")
            # 把生成好的 PDF 塞进之前写好的 OCR 提取管线中
            return _read_pdf_text_via_ocr(Path(tmp_pdf_path))
        except Exception as e:
            raise RuntimeError(f"DOCX 转 PDF 失败，请检查是否后台卡死了 WPS 进程: {e}")
        finally:
            if app is not None:
                try:
                    app.Quit()
                except Exception:
                    pass
            # 解析完成或报错后，尽量清理临时生成的 PDF 文件
            if os.path.exists(tmp_pdf_path):
                try:
                    os.remove(tmp_pdf_path)
                except OSError:
                    pass

    return ""
