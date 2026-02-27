"""
Exam and question management API endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
import structlog
import httpx

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user, require_admin, TokenData
from app.models.exam import Exam, ExamQuestion, QuestionType, DifficultyLevel
from app.models.session import ExamSession, ExamAnswer, SessionStatus

router = APIRouter()
logger = structlog.get_logger()


# Schemas
class QuestionResponse(BaseModel):
    id: str
    question_type: str
    title: str
    description: Optional[str]
    difficulty: str
    options: Optional[List[str]]  # For MCQ, without correct answer
    starter_code: Optional[str]  # For coding
    points: float
    order_index: int


class ExamResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    time_limit_minutes: int
    mcq_count: int
    coding_count: int
    proctoring_enabled: bool


class ExamWithQuestions(ExamResponse):
    questions: List[QuestionResponse]


class AnswerSubmit(BaseModel):
    question_id: str
    answer_type: str  # "mcq" or "coding"
    answer_content: Optional[str] = None  # For MCQ: option index
    code_submission: Optional[str] = None  # For coding


class CodeExecutionResult(BaseModel):
    success: bool
    output: Optional[str]
    error: Optional[str]
    test_results: Optional[List[dict]]
    execution_time_ms: Optional[int]
    metrics: Optional[dict]


@router.get("/", response_model=List[ExamResponse])
async def list_exams(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List available exams"""
    result = await db.execute(
        select(Exam).where(Exam.is_active == True)
    )
    exams = result.scalars().all()
    
    return [
        ExamResponse(
            id=e.id,
            title=e.title,
            description=e.description,
            time_limit_minutes=e.time_limit_minutes,
            mcq_count=e.mcq_count,
            coding_count=e.coding_count,
            proctoring_enabled=e.proctoring_enabled
        )
        for e in exams
    ]


@router.get("/{exam_id}", response_model=ExamWithQuestions)
async def get_exam(
    exam_id: str,
    session_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get exam with questions for a session"""
    # Verify session exists and is active
    session_result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == session_id,
                ExamSession.user_id == current_user.user_id,
                ExamSession.exam_id == exam_id,
                ExamSession.status == SessionStatus.IN_PROGRESS
            )
        )
    )
    session = session_result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=403, detail="No active session for this exam")
    
    # Get exam
    result = await db.execute(select(Exam).where(Exam.id == exam_id))
    exam = result.scalar_one_or_none()
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    # Get questions (without answers)
    questions_result = await db.execute(
        select(ExamQuestion)
        .where(ExamQuestion.exam_id == exam_id)
        .order_by(ExamQuestion.order_index)
    )
    questions = questions_result.scalars().all()
    
    return ExamWithQuestions(
        id=exam.id,
        title=exam.title,
        description=exam.description,
        time_limit_minutes=exam.time_limit_minutes,
        mcq_count=exam.mcq_count,
        coding_count=exam.coding_count,
        proctoring_enabled=exam.proctoring_enabled,
        questions=[
            QuestionResponse(
                id=q.id,
                question_type=q.question_type.value,
                title=q.title,
                description=q.description,
                difficulty=q.difficulty.value,
                options=q.options if q.question_type == QuestionType.MCQ else None,
                starter_code=q.starter_code if q.question_type == QuestionType.CODING else None,
                points=q.points,
                order_index=q.order_index
            )
            for q in questions
        ]
    )


@router.post("/{exam_id}/answer")
async def submit_answer(
    exam_id: str,
    session_id: str,
    answer: AnswerSubmit,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submit an answer to a question"""
    # Verify session
    session_result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == session_id,
                ExamSession.user_id == current_user.user_id,
                ExamSession.exam_id == exam_id,
                ExamSession.status == SessionStatus.IN_PROGRESS
            )
        )
    )
    session = session_result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=403, detail="No active session for this exam")
    
    # Get question
    question_result = await db.execute(
        select(ExamQuestion).where(ExamQuestion.id == answer.question_id)
    )
    question = question_result.scalar_one_or_none()
    
    if not question or question.exam_id != exam_id:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Check for existing answer
    existing_result = await db.execute(
        select(ExamAnswer).where(
            and_(
                ExamAnswer.session_id == session_id,
                ExamAnswer.question_id == answer.question_id
            )
        )
    )
    existing = existing_result.scalar_one_or_none()
    
    # Prepare answer
    is_correct = None
    score = None
    execution_result = None
    test_results = None
    code_metrics = None
    
    if answer.answer_type == "mcq" and answer.answer_content is not None:
        try:
            selected_index = int(answer.answer_content)
            is_correct = selected_index == question.correct_option_index
            score = question.points if is_correct else 0
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid MCQ answer")
    
    elif answer.answer_type == "coding" and answer.code_submission:
        # Execute code in sandbox
        try:
            exec_result = await execute_code(
                code=answer.code_submission,
                test_cases=question.test_cases or [],
                hidden_test_cases=question.hidden_test_cases or [],
                time_limit=question.time_limit_seconds,
                memory_limit=question.memory_limit_mb
            )
            execution_result = exec_result
            test_results = exec_result.get("test_results", [])
            code_metrics = exec_result.get("metrics", {})
            
            # Calculate score based on passing tests
            if test_results:
                passed = sum(1 for t in test_results if t.get("passed"))
                total = len(test_results)
                score = (passed / total) * question.points if total > 0 else 0
                is_correct = passed == total
        except Exception as e:
            logger.error("Code execution failed", error=str(e))
            execution_result = {"success": False, "error": str(e)}
    
    # Create or update answer
    if existing:
        existing.answer_content = answer.answer_content
        existing.code_submission = answer.code_submission
        existing.execution_result = execution_result
        existing.test_results = test_results
        existing.code_metrics = code_metrics
        existing.is_correct = is_correct
        existing.score = score
        existing.attempt_number += 1
        exam_answer = existing
    else:
        exam_answer = ExamAnswer(
            session_id=session_id,
            question_id=answer.question_id,
            answer_type=answer.answer_type,
            answer_content=answer.answer_content,
            code_submission=answer.code_submission,
            execution_result=execution_result,
            test_results=test_results,
            code_metrics=code_metrics,
            is_correct=is_correct,
            score=score,
            max_score=question.points
        )
        db.add(exam_answer)
    
    await db.commit()
    await db.refresh(exam_answer)
    
    logger.info("Answer submitted",
                session_id=session_id,
                question_id=answer.question_id,
                is_correct=is_correct)
    
    return {
        "message": "Answer submitted",
        "answer_id": exam_answer.id,
        "is_correct": is_correct,
        "score": score,
        "max_score": question.points,
        "execution_result": execution_result,
        "test_results": test_results,
        "code_metrics": code_metrics
    }


@router.post("/{exam_id}/run-code")
async def run_code(
    exam_id: str,
    session_id: str,
    code: str,
    question_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Run code without submitting (for testing)"""
    # Verify session
    session_result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == session_id,
                ExamSession.user_id == current_user.user_id,
                ExamSession.exam_id == exam_id,
                ExamSession.status == SessionStatus.IN_PROGRESS
            )
        )
    )
    if not session_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="No active session")
    
    # Get question for test cases
    question_result = await db.execute(
        select(ExamQuestion).where(ExamQuestion.id == question_id)
    )
    question = question_result.scalar_one_or_none()
    
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Execute code with visible test cases only
    result = await execute_code(
        code=code,
        test_cases=question.test_cases or [],
        hidden_test_cases=[],  # Don't run hidden tests
        time_limit=question.time_limit_seconds,
        memory_limit=question.memory_limit_mb
    )
    
    return result


async def execute_code(
    code: str,
    test_cases: List[dict],
    hidden_test_cases: List[dict],
    time_limit: int,
    memory_limit: int
) -> dict:
    """Execute code in sandbox"""
    try:
        async with httpx.AsyncClient(timeout=settings.SANDBOX_TIMEOUT_SECONDS + 5) as client:
            response = await client.post(
                f"{settings.SANDBOX_URL}/execute",
                json={
                    "code": code,
                    "test_cases": test_cases + hidden_test_cases,
                    "time_limit": time_limit,
                    "memory_limit": memory_limit
                }
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "success": False,
                    "error": f"Sandbox error: {response.text}"
                }
    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "Code execution timed out"
        }
    except Exception as e:
        logger.error("Sandbox connection error", error=str(e))
        # Fallback: simple execution (for development only)
        return await fallback_execute(code, test_cases + hidden_test_cases)


async def fallback_execute(code: str, test_cases: List[dict]) -> dict:
    """Fallback execution for development (not sandboxed!)"""
    import io
    import sys
    import ast
    from radon.complexity import cc_visit
    
    results = []
    output = ""
    error = None
    
    try:
        # Calculate code metrics
        complexity = cc_visit(code)
        avg_complexity = sum(c.complexity for c in complexity) / len(complexity) if complexity else 0
        line_count = len(code.split('\n'))
        
        metrics = {
            "cyclomatic_complexity": avg_complexity,
            "line_count": line_count,
            "function_count": len(complexity)
        }
        
        # Simple test execution
        for i, test in enumerate(test_cases):
            test_input = test.get("input", "")
            expected = test.get("expected_output", "")
            
            # Capture stdout
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            
            try:
                # Create isolated namespace
                namespace = {"__builtins__": __builtins__}
                
                # Inject input
                if test_input:
                    input_lines = test_input.strip().split('\n')
                    input_iter = iter(input_lines)
                    namespace['input'] = lambda prompt='': next(input_iter, '')
                
                exec(code, namespace)
                
                actual_output = sys.stdout.getvalue().strip()
                passed = actual_output == expected.strip()
                
                results.append({
                    "test_index": i,
                    "passed": passed,
                    "expected": expected,
                    "actual": actual_output,
                    "input": test_input
                })
            except Exception as e:
                results.append({
                    "test_index": i,
                    "passed": False,
                    "error": str(e),
                    "input": test_input
                })
            finally:
                sys.stdout = old_stdout
        
        return {
            "success": True,
            "test_results": results,
            "metrics": metrics
        }
        
    except SyntaxError as e:
        return {
            "success": False,
            "error": f"Syntax error: {e}",
            "test_results": []
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "test_results": results
        }
