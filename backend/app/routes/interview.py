from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.models.schemas import (
    StartRoleRequest,
    AnswerRequest,
    EndInterviewRequest,
    SessionResponse,
    InterviewReport,
)
from app.services.interview.interview_manager import get_interview_manager
from app.services.interview.resume_parser import ResumeParser

router = APIRouter(prefix="/interview", tags=["interview"])

resume_parser = ResumeParser()
interview_manager = get_interview_manager(resume_parser=resume_parser)


@router.post("/start/role", response_model=SessionResponse)
async def start_role_interview(request: StartRoleRequest):
    session = interview_manager.start_role_interview(
        role=request.role,
        mode=request.mode,
        max_questions=request.max_questions,
    )
    return SessionResponse(session=session)


@router.post("/start/resume", response_model=SessionResponse)
async def start_resume_interview(
    resume_file: UploadFile = File(...),
    resume_summary: str = Form(""),
    mode: str = Form("text"),
    max_questions: int = Form(6),
):
    try:
        session = interview_manager.start_resume_interview(
            resume_file=resume_file,
            filename=resume_file.filename,
            mode=mode,
            max_questions=max_questions,
        )

        if resume_summary and resume_summary.strip():
            session["resume_summary"] = resume_summary.strip()

        return SessionResponse(session=session)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error processing resume: {str(e)}",
        )


@router.post("/answer", response_model=SessionResponse)
async def submit_answer(request: AnswerRequest):
    try:
        session = interview_manager.submit_answer(
            session_id=request.session_id,
            answer=request.answer,
        )
        return SessionResponse(session=session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/end", response_model=SessionResponse)
async def end_interview(request: EndInterviewRequest):
    session = interview_manager.get_session(request.session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.get("is_finished"):
        session["current_question"] = "Interview ended. Thank you for your time!"
        session["current_stage"] = "wrap_up"
        session["status"] = "completed"
        session["is_finished"] = True

        if not session.get("final_report"):
            session["final_report"] = interview_manager._build_final_report(session)

        interview_manager.session_store.update_session(request.session_id, session)

    updated_session = interview_manager.get_session(request.session_id)
    return SessionResponse(session=updated_session)


@router.get("/report/{session_id}", response_model=InterviewReport)
async def get_interview_report(session_id: str):
    session = interview_manager.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    report = session.get("final_report")
    if not report:
        report = interview_manager._build_final_report(session)
        interview_manager.session_store.update_session(session_id, {"final_report": report})

    report["questions_asked"] = session.get("questions_asked", 0)
    return InterviewReport(**report)
