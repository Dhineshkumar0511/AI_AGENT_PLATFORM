"""
Database configuration and models
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models"""
    pass


# Handle different database URLs
DATABASE_URL = settings.DATABASE_URL

# Convert URL for async driver
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
elif DATABASE_URL.startswith("sqlite://"):
    DATABASE_URL = DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://")

# SQLite specific settings
if "sqlite" in DATABASE_URL:
    engine = create_async_engine(
        DATABASE_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    engine = create_async_engine(
        DATABASE_URL,
        echo=settings.DEBUG,
        pool_size=5,
        max_overflow=10,
    )

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    """Dependency for getting database sessions"""
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database tables and seed data"""
    async with engine.begin() as conn:
        # Import all models to ensure they're registered
        from app.models import User, Exam, ExamQuestion, ExamSession, ExamAnswer, ProctoringEvent, SessionTimeline, AuditLog, AgentState
        
        # Create tables
        await conn.run_sync(Base.metadata.create_all)
        
    logger.info("Database initialized successfully")
    
    # Seed sample exam
    await seed_sample_data()


async def seed_sample_data():
    """Seed sample exam data"""
    from app.models.exam import Exam, ExamQuestion, QuestionType, Difficulty
    from sqlalchemy import select
    
    async with async_session_factory() as session:
        # Check if exam exists
        result = await session.execute(select(Exam).where(Exam.id == "exam-001-demo"))
        if result.scalar_one_or_none():
            return
        
        # Create sample exam
        exam = Exam(
            id="exam-001-demo",
            title="Python Developer Assessment",
            description="Comprehensive assessment covering Python fundamentals, data structures, and coding skills.",
            time_limit_minutes=60,
            passing_score=70.0,
            mcq_count=5,
            coding_count=2,
            proctoring_enabled=True,
        )
        session.add(exam)
        
        # MCQ Questions
        mcqs = [
            ("q1-mcq", "Python Data Types", "Which of the following is NOT a valid Python data type?", 
             ["int", "str", "char", "float"], 2, Difficulty.EASY),
            ("q2-mcq", "List Comprehension", "What is the output of: [x**2 for x in range(3)]?", 
             ["[0, 1, 4]", "[1, 4, 9]", "[0, 1, 2]", "[1, 2, 3]"], 0, Difficulty.EASY),
            ("q3-mcq", "Dictionary Methods", "Which method returns all keys from a dictionary?", 
             [".items()", ".values()", ".keys()", ".get()"], 2, Difficulty.EASY),
            ("q4-mcq", "Exception Handling", "Which keyword is used to handle exceptions in Python?", 
             ["catch", "except", "handle", "error"], 1, Difficulty.MEDIUM),
            ("q5-mcq", "Time Complexity", "What is the average time complexity of searching in a hash table?", 
             ["O(n)", "O(log n)", "O(1)", "O(n²)"], 2, Difficulty.MEDIUM),
        ]
        
        for i, (qid, title, desc, opts, correct, diff) in enumerate(mcqs):
            q = ExamQuestion(
                id=qid, exam_id="exam-001-demo", question_type=QuestionType.MCQ,
                title=title, description=desc, difficulty=diff,
                options=opts, correct_option_index=correct, points=1.0, order_index=i
            )
            session.add(q)
        
        # Coding Questions
        coding1 = ExamQuestion(
            id="q6-code", exam_id="exam-001-demo", question_type=QuestionType.CODING,
            title="Two Sum", 
            description="""Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.

Example:
Input: nums = [2,7,11,15], target = 9
Output: [0, 1]""",
            difficulty=Difficulty.MEDIUM,
            starter_code="def two_sum(nums, target):\n    # Write your solution here\n    pass\n\nnums = list(map(int, input().split()))\ntarget = int(input())\nresult = two_sum(nums, target)\nprint(result[0], result[1])",
            test_cases=[{"input": "2 7 11 15\n9", "expected_output": "0 1"}],
            points=2.0, order_index=5
        )
        session.add(coding1)
        
        coding2 = ExamQuestion(
            id="q7-code", exam_id="exam-001-demo", question_type=QuestionType.CODING,
            title="Palindrome Check",
            description="""Write a function to check if a given string is a palindrome.
Ignore case and non-alphanumeric characters.

Example:
Input: "A man, a plan, a canal: Panama"
Output: True""",
            difficulty=Difficulty.EASY,
            starter_code="def is_palindrome(s):\n    # Write your solution here\n    pass\n\ns = input()\nprint(is_palindrome(s))",
            test_cases=[{"input": "A man, a plan, a canal: Panama", "expected_output": "True"}],
            points=2.0, order_index=6
        )
        session.add(coding2)
        
        await session.commit()
        logger.info("Sample exam data seeded")
