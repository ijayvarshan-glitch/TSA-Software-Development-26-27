
import json
from uuid import UUID, uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from ..config import BACKEND_DIR, DOCUMENTS_DIR, MAX_PDF_PAGES, MAX_UPLOAD_SIZE
from ..services.teaching_presenter import attach_teaching_steps
from ..services.pdf_pipeline import (
    analyze_document,
    build_lesson,
    extract_pdf_pages,
    validate_extracted_text,
)

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "healthy", "service": "RECALL backend"}


@router.get("/api/info")
async def api_info():
    return {
        "name": "RECALL",
        "version": "0.2.0",
        "description": "Learning platform for students",
    }


def _process_and_store_pdf(pdf_bytes: bytes, filename: str) -> dict:
    if len(pdf_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="PDF exceeds the upload size limit.")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="Invalid PDF file signature.")
    try:
        pages = extract_pdf_pages(pdf_bytes)
        if len(pages) > MAX_PDF_PAGES:
            raise HTTPException(status_code=413, detail=f"PDF exceeds the {MAX_PDF_PAGES}-page limit.")
        validate_extracted_text(pages)
        analysis = analyze_document(pages)
        lesson = attach_teaching_steps(build_lesson(filename, pages, analysis))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document_id = str(uuid4())
    file_size_bytes = len(pdf_bytes)
    document_dir = DOCUMENTS_DIR / document_id
    document_dir.mkdir(parents=True, exist_ok=False)
    try:
        (document_dir / "source.pdf").write_bytes(pdf_bytes)
        (document_dir / "extracted.json").write_text(json.dumps({"document_id":document_id,"filename":filename,"pages":pages},ensure_ascii=False,indent=2),encoding="utf-8")
        lesson_data = {"lesson_id":document_id,"document_id":document_id,**lesson,"file_size_bytes":file_size_bytes,"analysis":analysis}
        (document_dir / "lesson.json").write_text(json.dumps(lesson_data,ensure_ascii=False,indent=2),encoding="utf-8")
    except OSError as exc:
        import shutil
        shutil.rmtree(document_dir,ignore_errors=True)
        raise HTTPException(status_code=500,detail="Could not save the uploaded lesson.") from exc
    return {"document_id":document_id,"lesson_id":document_id,"filename":filename,"file_size_bytes":file_size_bytes,"page_count":len(pages),"concept_count":len(analysis["concepts"]),"lesson":lesson_data}


@router.post("/api/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415,detail="Only PDF files are supported in this version.")
    if file.content_type not in ("application/pdf","application/octet-stream",None):
        raise HTTPException(status_code=415,detail="Expected a PDF upload.")
    pdf_bytes = await file.read(MAX_UPLOAD_SIZE + 1)
    await file.close()
    return _process_and_store_pdf(pdf_bytes, filename)


@router.post("/api/documents/sample", status_code=status.HTTP_201_CREATED)
async def upload_included_sample():
    # use sample pdf for the pipeline (for initial testing)
    sample_path = BACKEND_DIR / "samples" / "sample_newtons_laws.pdf"
    if not sample_path.is_file():
        raise HTTPException(status_code=503,detail="The sample PDF is missing. Run scripts/make_sample_pdf.py from the project root.")
    try:
        pdf_bytes = sample_path.read_bytes()
    except OSError as exc:
        raise HTTPException(status_code=500,detail="Could not read the included sample PDF.") from exc
    return _process_and_store_pdf(pdf_bytes, sample_path.name)


@router.get("/api/lessons/{lesson_id}")
async def get_lesson(lesson_id: str):
    try:
        safe_id = str(UUID(lesson_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    path = DOCUMENTS_DIR / safe_id / "lesson.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Lesson not found.")

    try:
        lesson_data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(lesson_data.get("file_size_bytes"), int):
            source_path = DOCUMENTS_DIR / safe_id / "source.pdf"
            if source_path.is_file():
                lesson_data["file_size_bytes"] = source_path.stat().st_size
        return lesson_data
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Saved lesson could not be read.",
        ) from exc
