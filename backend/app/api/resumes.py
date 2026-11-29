from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from app.schemas.profile import ExtractedResume

from app.services.resume_parser import (
    parse_resume,
    ResumeParseError,
    MAX_PDF_SIZE
)

from app.services.llm import LLMServiceError


router = APIRouter(

    prefix="/resumes",

    tags=["Resumes"]
)


@router.post(

    "/parse",

    response_model=ExtractedResume
)
def parse_resume_endpoint(

    file: UploadFile = File(...),

    consent: bool = Form(False)
):

    if not consent:

        raise HTTPException(

            status_code=400,

            detail=(
                "Consent is required to process "
                "resume text using Gemini"
            )
        )

    if not file.filename or not (
        file.filename.lower().endswith(".pdf")
    ):

        raise HTTPException(

            status_code=400,

            detail="Only PDF resumes are supported"
        )

    pdf_bytes = file.file.read(
        MAX_PDF_SIZE + 1
    )

    if len(pdf_bytes) > MAX_PDF_SIZE:

        raise HTTPException(

            status_code=413,

            detail="Resume exceeds 5 MB"
        )

    try:

        return parse_resume(
            pdf_bytes
        )

    except ResumeParseError as exc:

        raise HTTPException(

            status_code=422,

            detail=str(exc)

        ) from exc

    except LLMServiceError as exc:

        raise HTTPException(

            status_code=503,

            detail=str(exc)

        ) from exc