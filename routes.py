from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.services.file_parser import parse_file
from app.services.ai_engine import generate_summary
from app.services.email_service import send_email
from app.core.config import settings
from app.models.schemas import AnalysisResponse, ErrorResponse
import logging
import re

logger = logging.getLogger(__name__)
limiter = Limiter(key_func=get_remote_address)
router = APIRouter()


def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_file(file: UploadFile) -> None:
    import os
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        429: {"model": ErrorResponse, "description": "Rate Limit Exceeded"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
    summary="Analyze sales data and send summary",
    description="""
Upload a CSV or XLSX sales file and provide a recipient email address.
The system will:
1. Parse and validate the uploaded file
2. Generate an AI-powered executive summary using Gemini/Groq
3. Send the formatted summary to the provided email address
4. Return a success confirmation with summary preview

**Rate limit**: 10 requests per minute per IP address
    """,
    tags=["Analysis"],
)
@limiter.limit("10/minute")
async def analyze_sales(
    request: Request,
    file: UploadFile = File(..., description="Sales data file (CSV or XLSX, max 10MB)"),
    email: str = Form(..., description="Recipient email address for the summary"),
):
    # Validate email
    if not validate_email(email):
        raise HTTPException(status_code=400, detail="Invalid email address format")

    # Validate file type
    validate_file(file)

    # Check file size
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
        )

    try:
        # Parse file
        logger.info(f"Parsing file: {file.filename} ({size_mb:.2f}MB)")
        df_summary = parse_file(content, file.filename)

        # Generate AI summary
        logger.info("Generating AI summary...")
        ai_summary = await generate_summary(df_summary)

        # Send email
        logger.info(f"Sending email to: {email}")
        await send_email(
            to_email=email,
            subject="📊 Your Q1 2026 Sales Insight Report - Rabbitt AI",
            summary=ai_summary,
            filename=file.filename,
        )

        return AnalysisResponse(
            success=True,
            message=f"Sales summary successfully generated and sent to {email}",
            summary_preview=ai_summary[:500] + "..." if len(ai_summary) > 500 else ai_summary,
            rows_processed=df_summary.get("row_count", 0),
            email_sent_to=email,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal processing error. Please try again.")


@router.get(
    "/status",
    summary="Check API status and configuration",
    tags=["Health"],
)
async def api_status():
    return {
        "status": "operational",
        "ai_provider": settings.AI_PROVIDER,
        "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
        "allowed_formats": settings.ALLOWED_EXTENSIONS,
        "rate_limit": f"{settings.RATE_LIMIT_PER_MINUTE} requests/minute",
    }
