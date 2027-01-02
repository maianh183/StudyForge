from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.ai.contracts import ProviderStatus
from app.ai.providers import GeminiProvider, MockAIProvider, OpenAIProvider
from app.ai.router import AIProviderRouter
from app.core.config import Settings, get_settings
from app.db import get_db
from app.documents.schemas import DocumentContentResponse, DocumentResponse, DocumentUploadResponse, PasteTextRequest, RenameDocumentRequest
from app.documents.service import DocumentService, DocumentValidationError
from app.models import Document
from app.quiz.schemas import AnswerRequest, AssessmentResultResponse, QuestionCreate, QuestionResponse, QuizCreate, QuizResponse, QuizSessionResponse, StartSessionRequest
from app.quiz.service import QuizService, QuizServiceError

router = APIRouter(prefix="/api")


def build_router(settings: Settings) -> AIProviderRouter:
    providers = {
        "mock": MockAIProvider(),
        "openai": OpenAIProvider(settings.openai_api_key, settings.openai_model),
        "gemini": GeminiProvider(settings.gemini_api_key, settings.gemini_model),
    }
    return AIProviderRouter(providers, primary=settings.ai_primary_provider, fallbacks=settings.fallback_providers, allow_paid_fallback=settings.ai_allow_paid_fallback, max_retries=settings.ai_max_retries)


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "studyforge-api"}


@router.get("/ai/providers", response_model=list[ProviderStatus])
def provider_status(settings: Settings = Depends(get_settings)) -> list[ProviderStatus]:
    return [provider.status() for provider in build_router(settings).providers.values()]


@router.get("/ai/settings")
def ai_settings(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    return {"primary_provider": settings.ai_primary_provider, "fallback_providers": settings.fallback_providers, "allow_paid_fallback": settings.ai_allow_paid_fallback, "max_retries": settings.ai_max_retries, "request_timeout_seconds": settings.ai_request_timeout_seconds}


def document_service(settings: Settings = Depends(get_settings)) -> DocumentService:
    return DocumentService(settings)


def get_document(document_id: str, db: Session) -> Document:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.post("/documents/upload", response_model=list[DocumentUploadResponse])
async def upload_documents(files: list[UploadFile] = File(...), db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> list[DocumentUploadResponse]:
    results: list[DocumentUploadResponse] = []
    for upload in files:
        try:
            data = await upload.read()
            document, duplicate = service.create_from_bytes(db, upload.filename or "document.txt", data)
            results.append(DocumentUploadResponse(document=service._response(document), duplicate=duplicate))
        except DocumentValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return results


@router.post("/documents/paste", response_model=DocumentUploadResponse)
def create_pasted_document(request: PasteTextRequest, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> DocumentUploadResponse:
    try:
        document, duplicate = service.create_from_bytes(db, f"{request.display_name}.txt", request.text.encode("utf-8"), request.display_name)
        return DocumentUploadResponse(document=service._response(document), duplicate=duplicate)
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(search: str | None = Query(default=None, max_length=100), status: str | None = Query(default=None, max_length=32), skip: int = Query(default=0, ge=0), limit: int = Query(default=50, ge=1, le=100), db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> list[DocumentResponse]:
    query = select(Document).order_by(Document.created_at.desc()).offset(skip).limit(limit)
    if search:
        query = query.where(Document.display_name.ilike(f"%{search}%"))
    if status:
        query = query.where(Document.processing_status == status.upper())
    return [service._response(document) for document in db.scalars(query).all()]


@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document_metadata(document_id: str, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> DocumentResponse:
    return service._response(get_document(document_id, db))


@router.get("/documents/{document_id}/content", response_model=DocumentContentResponse)
def get_document_content(document_id: str, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> DocumentContentResponse:
    document = get_document(document_id, db)
    return DocumentContentResponse(document=service._response(document), blocks=service.content(db, document))


@router.patch("/documents/{document_id}", response_model=DocumentResponse)
def rename_document(document_id: str, request: RenameDocumentRequest, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> DocumentResponse:
    document = get_document(document_id, db)
    document.display_name = request.display_name.strip()
    db.commit()
    db.refresh(document)
    return service._response(document)


@router.post("/documents/{document_id}/retry", response_model=DocumentResponse)
def retry_document(document_id: str, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> DocumentResponse:
    document = get_document(document_id, db)
    try:
        return service._response(service.retry(db, document))
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, db: Session = Depends(get_db), service: DocumentService = Depends(document_service)) -> None:
    document = get_document(document_id, db)
    service.delete(db, document)


def quiz_service() -> QuizService:
    return QuizService()


def quiz_error(exc: QuizServiceError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


@router.post("/quiz/questions", response_model=QuestionResponse)
def create_question(request: QuestionCreate, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuestionResponse:
    try:
        return service.create_question(db, request)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.get("/quiz/questions", response_model=list[QuestionResponse])
def list_questions(limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> list[QuestionResponse]:
    return service.list_questions(db, limit)


@router.get("/quiz/questions/{question_id}", response_model=QuestionResponse)
def get_question(question_id: str, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuestionResponse:
    question = db.get(__import__("app.models", fromlist=["Question"]).Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return service.question_response(question, db)


@router.post("/quiz/definitions", response_model=QuizResponse)
def create_quiz_definition(request: QuizCreate, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizResponse:
    try:
        return service.create_quiz(db, request)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.get("/quiz/definitions", response_model=list[QuizResponse])
def list_quiz_definitions(db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> list[QuizResponse]:
    return service.list_quizzes(db)


@router.post("/quiz/synthetic", response_model=QuizResponse)
def create_synthetic_quiz(db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizResponse:
    return service.seed_synthetic(db)


@router.post("/quiz/definitions/{quiz_id}/sessions", response_model=QuizSessionResponse)
def start_quiz_session(quiz_id: str, request: StartSessionRequest, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizSessionResponse:
    try:
        return service.start_session(db, quiz_id, request.mode)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.get("/quiz/sessions/{session_id}", response_model=QuizSessionResponse)
def get_quiz_session(session_id: str, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizSessionResponse:
    session = db.get(__import__("app.models", fromlist=["QuizSession"]).QuizSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return service.session_response(db, session)


@router.post("/quiz/sessions/{session_id}/answers", response_model=QuizSessionResponse)
def save_quiz_answer(session_id: str, request: AnswerRequest, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizSessionResponse:
    try:
        return service.save_answer(db, session_id, request)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.post("/quiz/sessions/{session_id}/submit", response_model=AssessmentResultResponse)
def submit_quiz_session(session_id: str, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> AssessmentResultResponse:
    try:
        return service.submit(db, session_id)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.get("/quiz/sessions/{session_id}/results", response_model=AssessmentResultResponse)
def get_quiz_results(session_id: str, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> AssessmentResultResponse:
    try:
        return service.results(db, session_id)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc


@router.post("/quiz/sessions/{session_id}/retake", response_model=QuizSessionResponse)
def retake_quiz(session_id: str, db: Session = Depends(get_db), service: QuizService = Depends(quiz_service)) -> QuizSessionResponse:
    try:
        return service.retake(db, session_id)
    except QuizServiceError as exc:
        raise quiz_error(exc) from exc
