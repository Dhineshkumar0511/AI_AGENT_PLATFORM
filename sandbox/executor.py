"""Sandboxed Python Code Executor"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import subprocess
import tempfile
import os
import sys
import io
import time
import resource
from radon.complexity import cc_visit

app = FastAPI(title="Code Execution Sandbox")

class TestCase(BaseModel):
    input: str = ""
    expected_output: str = ""

class ExecutionRequest(BaseModel):
    code: str
    test_cases: List[TestCase] = []
    time_limit: int = 10
    memory_limit: int = 256

class TestResult(BaseModel):
    test_index: int
    passed: bool
    expected: str
    actual: str
    input: str = ""
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None

class ExecutionResponse(BaseModel):
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    test_results: List[TestResult] = []
    execution_time_ms: Optional[int] = None
    metrics: Optional[dict] = None

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/execute", response_model=ExecutionResponse)
async def execute_code(request: ExecutionRequest):
    """Execute Python code in sandbox"""
    try:
        complexity = cc_visit(request.code)
        avg_complexity = sum(c.complexity for c in complexity) / len(complexity) if complexity else 0
        line_count = len(request.code.split('\n'))
        metrics = {"cyclomatic_complexity": round(avg_complexity, 2), "line_count": line_count, "function_count": len(complexity)}
    except:
        metrics = {"cyclomatic_complexity": 0, "line_count": len(request.code.split('\n')), "function_count": 0}
    
    if not request.test_cases:
        result = run_code_simple(request.code, "", request.time_limit)
        return ExecutionResponse(
            success=result["success"],
            output=result.get("output"),
            error=result.get("error"),
            execution_time_ms=result.get("execution_time_ms"),
            metrics=metrics
        )
    
    test_results = []
    all_passed = True
    
    for i, test in enumerate(request.test_cases):
        result = run_code_simple(request.code, test.input, request.time_limit)
        
        actual_output = result.get("output", "").strip()
        expected_output = test.expected_output.strip()
        passed = actual_output == expected_output and result["success"]
        
        if not passed:
            all_passed = False
        
        test_results.append(TestResult(
            test_index=i,
            passed=passed,
            expected=expected_output,
            actual=actual_output,
            input=test.input,
            error=result.get("error"),
            execution_time_ms=result.get("execution_time_ms")
        ))
    
    return ExecutionResponse(success=all_passed, test_results=test_results, metrics=metrics)

def run_code_simple(code: str, input_data: str, time_limit: int) -> dict:
    """Run code with simple subprocess isolation"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        temp_file = f.name
    
    try:
        start_time = time.time()
        result = subprocess.run(
            [sys.executable, temp_file],
            input=input_data,
            capture_output=True,
            text=True,
            timeout=time_limit
        )
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        if result.returncode == 0:
            return {"success": True, "output": result.stdout, "execution_time_ms": execution_time_ms}
        else:
            return {"success": False, "output": result.stdout, "error": result.stderr, "execution_time_ms": execution_time_ms}
    
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"Execution timed out ({time_limit}s)"}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        os.unlink(temp_file)
