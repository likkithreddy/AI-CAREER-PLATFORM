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
from app.services.storage_service import StorageService

router = APIRouter(prefix="/interview", tags=["interview"])

resume_parser = ResumeParser()
interview_manager = get_interview_manager(resume_parser=resume_parser)


@router.post("/start/role", response_model=SessionResponse)
async def start_role_interview(request: StartRoleRequest):
    try:
        session = interview_manager.start_role_interview(
            role=request.role,
            mode=request.mode,
            max_questions=request.max_questions,
        )
        
        # Store interview session in MongoDB
        mongo_id = await StorageService.store_interview_session(
            session_id=session["session_id"],
            interview_type="role",
            user_id=request.user_id,
            role=request.role,
            mode=request.mode,
            max_questions=request.max_questions,
        )
        
        # Add MongoDB ID to session
        session["mongo_id"] = mongo_id
        
        return SessionResponse(session=session)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error starting interview: {str(e)}"
        )


@router.post("/start/resume", response_model=SessionResponse)
async def start_resume_interview(
    resume_file: UploadFile = File(...),
    resume_summary: str = Form(""),
    mode: str = Form("text"),
    max_questions: int = Form(6),
    user_id: str = Form(None),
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

        # Store interview session in MongoDB
        mongo_id = await StorageService.store_interview_session(
            session_id=session["session_id"],
            interview_type="resume",
            user_id=user_id,
            resume_filename=resume_file.filename,
            mode=mode,
            max_questions=max_questions,
        )
        
        # Add MongoDB ID to session
        session["mongo_id"] = mongo_id
        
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
        
        # Update session in MongoDB
        await StorageService.update_interview_session(
            session_id=request.session_id,
            update_data={
                "questions_asked": session.get("questions_asked", 0),
                "transcript": session.get("transcript", []),
                "last_answer": session.get("last_answer", ""),
                "current_question": session.get("current_question", ""),
                "current_stage": session.get("current_stage", ""),
                "is_finished": session.get("is_finished", False),
            }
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
        
        # Mark interview as completed in MongoDB
        await StorageService.mark_interview_completed(
            session_id=request.session_id,
            final_report=session.get("final_report")
        )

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


# ==================== DATA RETRIEVAL ENDPOINTS ====================

@router.get("/sessions")
async def get_user_sessions(user_id: str = None, status: str = None, limit: int = 20):
    """Get all interview sessions for a user."""
    try:
        sessions = await StorageService.list_interview_sessions(
            user_id=user_id,
            status=status,
            limit=limit
        )
        # Convert ObjectId to string for JSON serialization
        for session in sessions:
            session["_id"] = str(session["_id"])
            if session.get("resume_id"):
                session["resume_id"] = str(session["resume_id"])
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving sessions: {str(e)}"
        )


@router.get("/sessions/{session_id}/mongodb")
async def get_session_from_mongodb(session_id: str):
    """Get a specific interview session from MongoDB by session_id."""
    try:
        session = await StorageService.get_interview_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        session["_id"] = str(session["_id"])
        if session.get("resume_id"):
            session["resume_id"] = str(session["resume_id"])
        return session
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving session: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def delete_interview_session(session_id: str):
    """Delete an interview session by session_id."""
    try:
        success = await StorageService.delete_interview_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session deleted successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error deleting session: {str(e)}"
        )
