from fastapi import APIRouter, File, UploadFile, Form, HTTPException
import shutil
import os

from app.models.schemas import (
    AnalysisResult,
    UploadResumeResponse,
)
from app.services.storage_service import StorageService

# Import all the resume analysis functions
from app.services.resume.parser import extract_resume_data, extract_text_from_pdf, extract_text_from_docx, extract_sections, normalize_with_onet, categorize_skills
from app.services.resume.matching import (
    skill_overlap_score,
    category_overlap_score,
    tfidf_similarity,
    semantic_similarity,
    compute_final_score
)
from app.services.resume.explainability import (
    classify_missing_skills,
    generate_score_breakdown,
    generate_explanation
)
from app.services.resume.weighted_scoring import calculate_weighted_skill_score
from app.services.resume.recommendations import generate_recommendations
from app.services.resume.learning_roadmap import generate_learning_roadmap
from app.services.resume.gemini_service import generate_learning_plan_batch
from app.services.resume.youtube_service import fetch_youtube_links
from app.services.resume.simulation_engine import simulate_skill_improvement

router = APIRouter(prefix="/resume", tags=["resume"])

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@router.post("/analyze", response_model=AnalysisResult)
async def analyze(
    resume: UploadFile = File(...),
    job_description_file: UploadFile = File(None),
    job_description_text: str = Form(None),
    user_id: str = Form(None)
):
    """Analyze resume against job description and return matching scores and recommendations."""
    
    try:
        # Save Resume
        resume_path = os.path.join(UPLOAD_FOLDER, resume.filename)
        with open(resume_path, "wb") as buffer:
            shutil.copyfileobj(resume.file, buffer)

        resume_data = extract_resume_data(resume_path)
        resume_skills = resume_data["cleaned_skills"]
        resume_categories = resume_data["onet_categorized_skills"]
        resume_text = "\n".join(
            resume_data["sections"]["skills"] +
            resume_data["sections"]["projects"] +
            resume_data["sections"]["experience"]
        )

        # Store resume in MongoDB
        resume_id = await StorageService.store_resume(
            filename=f"resume_{user_id}_{resume.filename}" if user_id else resume.filename,
            original_filename=resume.filename,
            extracted_text=resume_text,
            extracted_data=resume_data,
            skills=resume_skills,
            categories=resume_categories,
            user_id=user_id,
            file_path=resume_path
        )

        # Handle JD Input (Flexible)
        jd_text = ""
        jd_title = "Uploaded Job Description"
        jd_company = "Unknown"
        jd_filename = None

        # Case 1: JD uploaded as file
        if job_description_file:
            jd_path = os.path.join(UPLOAD_FOLDER, job_description_file.filename)
            with open(jd_path, "wb") as buffer:
                shutil.copyfileobj(job_description_file.file, buffer)

            if jd_path.endswith(".pdf"):
                jd_text = extract_text_from_pdf(jd_path)
            elif jd_path.endswith(".docx"):
                jd_text = extract_text_from_docx(jd_path)
            
            jd_filename = job_description_file.filename

        # Case 2: JD entered as raw text
        elif job_description_text:
            jd_text = job_description_text

        else:
            raise HTTPException(
                status_code=400,
                detail="Please provide job description as file or text."
            )

        # Parse JD
        jd_skills = normalize_with_onet([jd_text])
        jd_categories = categorize_skills(jd_skills)

        # Store JD in MongoDB
        jd_id = await StorageService.store_jd(
            title=jd_title,
            company=jd_company,
            description_text=jd_text,
            skills=jd_skills,
            categories=jd_categories,
            user_id=user_id,
            file_path=os.path.join(UPLOAD_FOLDER, jd_filename) if jd_filename else None
        )

        # Compute Scores
        s_score = calculate_weighted_skill_score(resume_skills, jd_skills)
        c_score = category_overlap_score(resume_categories, jd_categories)
        tfidf_score = tfidf_similarity(resume_text, jd_text)
        sem_score = semantic_similarity(resume_text, jd_text)

        final_score = compute_final_score(s_score, c_score, tfidf_score, sem_score)

        missing_skills = list(set(jd_skills) - set(resume_skills))
        matched_skills = list(set(jd_skills).intersection(set(resume_skills)))

        classification = classify_missing_skills(missing_skills)
        recommendations = generate_recommendations(
            classification["critical_missing"],
            classification["moderate_missing"]
        )
        learning_roadmap = generate_learning_roadmap(
            classification["critical_missing"],
            classification["moderate_missing"]
        )
        
        score_simulation = simulate_skill_improvement(
            resume_skills,
            jd_skills,
            c_score,
            tfidf_score,
            sem_score,
            missing_skills,
            classification["critical_missing"],
            classification["moderate_missing"],
            classification["optional_missing"]
        )
        
        missing_for_learning = classification["critical_missing"] + classification["moderate_missing"] + classification["optional_missing"]

        gemini_plans = generate_learning_plan_batch(missing_for_learning)

        learning_output = []

        for plan in gemini_plans:
            yt_links = fetch_youtube_links(plan["skill"], max_results=3)

            learning_output.append({
                "skill": plan["skill"],
                "priority": "High" if plan["skill"] in classification["critical_missing"] else "Medium",
                "recommendation": plan["recommendation"],
                "roadmap_steps": plan["roadmap_steps"],
                "estimated_time": plan["estimated_time"],
                "career_impact": plan["career_impact"],
                "youtube_links": yt_links
            })

        breakdown = generate_score_breakdown(s_score, c_score, tfidf_score, sem_score)

        explanation_text = generate_explanation(
            final_score,
            matched_skills,
            classification["critical_missing"]
        )

        # Prepare analysis result
        analysis_result = AnalysisResult(
            resume_skills=resume_skills,
            jd_skills=jd_skills,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            critical_missing=classification["critical_missing"],
            moderate_missing=classification["moderate_missing"],
            optional_missing=classification["optional_missing"],
            score_breakdown=breakdown,
            final_readiness_score=final_score,
            learning_plan=learning_output,
            explanation=explanation_text,
            score_simulation=score_simulation,
        )

        # Store analysis result in MongoDB
        analysis_id = await StorageService.store_analysis_result(
            resume_filename=resume.filename,
            jd_title=jd_title,
            resume_skills=resume_skills,
            jd_skills=jd_skills,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            critical_missing=classification["critical_missing"],
            moderate_missing=classification["moderate_missing"],
            optional_missing=classification["optional_missing"],
            score_breakdown=breakdown,
            final_readiness_score=final_score,
            learning_plan=learning_output,
            explanation=explanation_text,
            score_simulation=score_simulation,
            user_id=user_id,
            resume_id=resume_id,
            jd_id=jd_id
        )

        return analysis_result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error analyzing resume: {str(e)}"
        )


@router.post("/upload", response_model=UploadResumeResponse)
async def upload_resume(file: UploadFile = File(...), user_id: str = Form(None)):
    """Upload and extract resume data, store in MongoDB."""
    try:
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        extracted_data = extract_resume_data(file_path)
        
        # Extract text and skills
        resume_text = "\n".join(
            extracted_data["sections"]["skills"] +
            extracted_data["sections"]["projects"] +
            extracted_data["sections"]["experience"]
        )
        resume_skills = extracted_data["cleaned_skills"]
        resume_categories = extracted_data["onet_categorized_skills"]
        
        # Store in MongoDB
        resume_id = await StorageService.store_resume(
            filename=f"resume_{user_id}_{file.filename}" if user_id else file.filename,
            original_filename=file.filename,
            extracted_text=resume_text,
            extracted_data=extracted_data,
            skills=resume_skills,
            categories=resume_categories,
            user_id=user_id,
            file_path=file_path
        )

        return UploadResumeResponse(
            filename=file.filename,
            extracted_data={
                **extracted_data,
                "resume_id": resume_id  # Return the MongoDB ID
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error uploading resume: {str(e)}"
        )


# ==================== DATA RETRIEVAL ENDPOINTS ====================

@router.get("/resumes")
async def get_user_resumes(user_id: str = None, limit: int = 20):
    """Get all resumes for a user."""
    try:
        resumes = await StorageService.list_resumes(user_id=user_id, limit=limit)
        # Convert ObjectId to string for JSON serialization
        for resume in resumes:
            resume["_id"] = str(resume["_id"])
        return {"resumes": resumes}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving resumes: {str(e)}"
        )


@router.get("/resumes/{resume_id}")
async def get_resume_by_id(resume_id: str):
    """Get a specific resume by ID."""
    try:
        resume = await StorageService.get_resume(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")
        resume["_id"] = str(resume["_id"])
        return resume
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving resume: {str(e)}"
        )


@router.get("/jds")
async def get_user_jds(user_id: str = None, limit: int = 20):
    """Get all job descriptions for a user."""
    try:
        jds = await StorageService.list_jds(user_id=user_id, limit=limit)
        # Convert ObjectId to string for JSON serialization
        for jd in jds:
            jd["_id"] = str(jd["_id"])
        return {"jds": jds}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving job descriptions: {str(e)}"
        )


@router.get("/jds/{jd_id}")
async def get_jd_by_id(jd_id: str):
    """Get a specific job description by ID."""
    try:
        jd = await StorageService.get_jd(jd_id)
        if not jd:
            raise HTTPException(status_code=404, detail="Job description not found")
        jd["_id"] = str(jd["_id"])
        return jd
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving job description: {str(e)}"
        )


@router.get("/analysis-results")
async def get_user_analysis_results(user_id: str = None, limit: int = 20):
    """Get all analysis results for a user."""
    try:
        results = await StorageService.list_analysis_results(user_id=user_id, limit=limit)
        # Convert ObjectId to string for JSON serialization
        for result in results:
            result["_id"] = str(result["_id"])
            if result.get("resume_id"):
                result["resume_id"] = str(result["resume_id"])
            if result.get("jd_id"):
                result["jd_id"] = str(result["jd_id"])
        return {"analysis_results": results}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving analysis results: {str(e)}"
        )


@router.get("/analysis-results/{analysis_id}")
async def get_analysis_result_by_id(analysis_id: str):
    """Get a specific analysis result by ID."""
    try:
        result = await StorageService.get_analysis_result(analysis_id)
        if not result:
            raise HTTPException(status_code=404, detail="Analysis result not found")
        result["_id"] = str(result["_id"])
        if result.get("resume_id"):
            result["resume_id"] = str(result["resume_id"])
        if result.get("jd_id"):
            result["jd_id"] = str(result["jd_id"])
        return result
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error retrieving analysis result: {str(e)}"
        )


@router.delete("/resumes/{resume_id}")
async def delete_resume_by_id(resume_id: str):
    """Delete a resume by ID."""
    try:
        success = await StorageService.delete_resume(resume_id)
        if not success:
            raise HTTPException(status_code=404, detail="Resume not found")
        return {"message": "Resume deleted successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error deleting resume: {str(e)}"
        )


@router.delete("/analysis-results/{analysis_id}")
async def delete_analysis_result_by_id(analysis_id: str):
    """Delete an analysis result by ID."""
    try:
        success = await StorageService.delete_analysis_result(analysis_id)
        if not success:
            raise HTTPException(status_code=404, detail="Analysis result not found")
        return {"message": "Analysis result deleted successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error deleting analysis result: {str(e)}"
        )
