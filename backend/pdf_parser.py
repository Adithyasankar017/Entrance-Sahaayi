import os
import re
import shutil
import subprocess
import tempfile
from typing import List, Dict, Any

try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    from PIL import Image, ImageOps, ImageEnhance
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import pytesseract
    HAS_PYTESSERACT = True
except ImportError:
    HAS_PYTESSERACT = False

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

class DocumentParser:
    """Extracts text from PDF, TXT, and image marksheet files and splits them into clean, searchable chunks with metadata."""

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 80):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def parse_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Parses a file (.pdf, .txt, .md, .jpg, .jpeg, .png) and returns structured chunk dictionaries."""
        ext = os.path.splitext(file_path)[1].lower()
        file_name = os.path.basename(file_path)

        if ext == ".pdf":
            text_blocks = self._extract_text_from_pdf(file_path)
        elif ext in [".txt", ".md", ".json"]:
            text_blocks = self._extract_text_from_txt(file_path)
        elif ext in IMAGE_EXTENSIONS:
            text_blocks = self._extract_text_from_image(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")

        min_chunk_len = 3 if ext in IMAGE_EXTENSIONS else 20
        chunks = []
        chunk_id = 0
        for block in text_blocks:
            page_num = block.get("page", 1)
            raw_text = block.get("text", "")
            
            # Split raw text into manageable chunks
            splitted = self._chunk_text(raw_text)
            for chunk_str in splitted:
                if len(chunk_str.strip()) < min_chunk_len:
                    continue
                chunks.append({
                    "id": f"{file_name}_p{page_num}_c{chunk_id}",
                    "file_name": file_name,
                    "page": page_num,
                    "content": chunk_str.strip(),
                    "source": f"{file_name} (Page {page_num})"
                })
                chunk_id += 1
                
        return chunks

    def _extract_text_from_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        blocks = []
        if HAS_PYPDF:
            try:
                reader = pypdf.PdfReader(file_path)
                for idx, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    if text.strip():
                        blocks.append({"page": idx + 1, "text": text})
            except Exception as e:
                print(f"Error extracting PDF via pypdf: {e}")
        
        # Fallback if text empty or pypdf not available
        if not blocks:
            # Read binary as clean ASCII string fallback if needed
            with open(file_path, "rb") as f:
                content = f.read().decode("latin-1", errors="ignore")
                cleaned = re.sub(r'[^\x20-\x7E\n\r\t]', ' ', content)
                blocks.append({"page": 1, "text": cleaned})

        return blocks

    def _extract_text_from_txt(self, file_path: str) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        return [{"page": 1, "text": text}]

    def _prepare_image_for_ocr(self, file_path: str) -> str:
        """Validates, auto-orients, upscales small photos, and saves a clean PNG for OCR."""
        if not HAS_PIL:
            raise RuntimeError("Pillow library is required to process marksheet images.")

        try:
            with Image.open(file_path) as raw_img:
                img = ImageOps.exif_transpose(raw_img).convert("RGB")
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted image file: {exc}") from exc

        # Upscale lower-resolution marksheet photos for cleaner OCR line recognition
        min_dim = min(img.width, img.height)
        if min_dim > 0 and img.width < 1400:
            scale = min(3.0, 1400.0 / img.width)
            new_size = (int(img.width * scale), int(img.height * scale))
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        img = ImageEnhance.Contrast(img).enhance(1.25)

        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp_path = tmp.name
        tmp.close()
        img.save(tmp_path, format="PNG")
        return tmp_path

    def _ocr_with_tesseract(self, image_path: str) -> str:
        """Runs Tesseract OCR if pytesseract and the tesseract binary are available."""
        if not HAS_PYTESSERACT:
            return ""
        tesseract_cmd = shutil.which("tesseract")
        if not tesseract_cmd:
            for candidate in (
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            ):
                if os.path.exists(candidate):
                    tesseract_cmd = candidate
                    break
        if not tesseract_cmd:
            return ""

        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        with Image.open(image_path) as img:
            return (pytesseract.image_to_string(img) or "").strip()

    def _ocr_with_windows_winrt(self, image_path: str) -> str:
        """Uses built-in Windows.Media.Ocr via PowerShell (works offline with no external binaries)."""
        ps_script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
Function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Foundation.IAsyncOperation`1,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null

$imgPath = $env:OCR_IMG_PATH
$fs = [System.IO.File]::OpenRead($imgPath)
try {
    $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if (-not $engine) {
        $lang = [Windows.Globalization.Language]::new("en-US")
        $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
    }
    if (-not $engine) {
        throw "No Windows OCR language pack available."
    }
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    if ($result -and $result.Lines) {
        $result.Lines | ForEach-Object { $_.Text }
    } elseif ($result -and $result.Text) {
        Write-Output $result.Text
    }
} finally {
    $fs.Close()
}
"""
        env = os.environ.copy()
        env["OCR_IMG_PATH"] = os.path.abspath(image_path)
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
        )
        if proc.returncode != 0:
            err_msg = (proc.stderr or "").strip()
            raise RuntimeError(f"Windows OCR failed: {err_msg or 'unknown error'}")
        return (proc.stdout or "").strip()

    def _extract_text_from_image(self, file_path: str) -> List[Dict[str, Any]]:
        """Extracts readable text from a JPG/JPEG/PNG marksheet image using OCR."""
        tmp_png = self._prepare_image_for_ocr(file_path)
        try:
            text = ""
            try:
                text = self._ocr_with_tesseract(tmp_png)
            except Exception as exc:
                print(f"[DocumentParser] Tesseract OCR skipped/failed: {exc}")

            if not text and os.name == "nt":
                text = self._ocr_with_windows_winrt(tmp_png)

            return [{"page": 1, "text": text.strip()}]
        finally:
            if tmp_png and os.path.exists(tmp_png):
                try:
                    os.remove(tmp_png)
                except OSError:
                    pass

    def _chunk_text(self, text: str) -> List[str]:
        """Recursive splitter using paragraph double-newlines, single-newlines, or space boundaries."""
        text = re.sub(r'\r\n', '\n', text)
        paragraphs = text.split('\n\n')
        
        result_chunks = []
        current_chunk = ""

        for paragraph in paragraphs:
            clean_p = paragraph.strip()
            if not clean_p:
                continue

            if len(current_chunk) + len(clean_p) + 2 <= self.chunk_size:
                current_chunk = f"{current_chunk}\n\n{clean_p}".strip()
            else:
                if current_chunk:
                    result_chunks.append(current_chunk)
                
                # If paragraph itself is larger than chunk size, split by sentences or hard length
                if len(clean_p) > self.chunk_size:
                    sub_chunks = self._hard_split(clean_p)
                    result_chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                else:
                    current_chunk = clean_p

        if current_chunk:
            result_chunks.append(current_chunk)

        return result_chunks

    def _hard_split(self, text: str) -> List[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - self.chunk_overlap
        return chunks
