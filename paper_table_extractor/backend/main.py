#!/usr/bin/env python3
"""
FastAPI 백엔드 서버 - 논문 표 추출기
"""

import os
import sys
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List
import json
import time
import uuid
from datetime import datetime

# FastAPI 및 관련 라이브러리
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# 내부 모듈
sys.path.append(str(Path(__file__).parent.parent))
from src.pipeline import PaperTableExtractionPipeline

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI 앱 초기화
app = FastAPI(
    title="논문 표 추출기 API",
    description="학술 논문 PDF에서 표 데이터를 자동으로 추출하여 구조화된 JSON으로 변환하는 API",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 서빙 (React 빌드 파일)
app.mount("/static", StaticFiles(directory="frontend/build/static"), name="static")

# 전역 변수
pipeline = None
processing_tasks = {}  # 작업 상태 추적

# Pydantic 모델
class ProcessingRequest(BaseModel):
    model_name: str = "gpt2"
    use_llm: bool = True

class ProcessingStatus(BaseModel):
    task_id: str
    status: str  # "pending", "processing", "completed", "error"
    progress: float  # 0.0 to 1.0
    message: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class ProcessingResponse(BaseModel):
    task_id: str
    message: str

# 파이프라인 초기화
async def initialize_pipeline():
    """파이프라인 초기화"""
    global pipeline
    try:
        config = {
            'output_dir': 'output',
            'pdf_parser': {},
            'table_extractor': {},
            'llm': {}
        }
        pipeline = PaperTableExtractionPipeline(config)
        logger.info("파이프라인 초기화 완료")
    except Exception as e:
        logger.error(f"파이프라인 초기화 실패: {e}")
        raise

# 백그라운드 작업
async def process_pdf_task(task_id: str, file_path: str, model_name: str, use_llm: bool):
    """PDF 처리 백그라운드 작업"""
    try:
        # 상태 업데이트: 처리 시작
        processing_tasks[task_id].status = "processing"
        processing_tasks[task_id].progress = 0.1
        processing_tasks[task_id].message = "파이프라인 초기화 중..."
        processing_tasks[task_id].updated_at = datetime.now()
        
        # LLM 초기화
        if use_llm:
            pipeline.initialize_llm(model_name, use_quantization=False)
        
        # 상태 업데이트: PDF 파싱
        processing_tasks[task_id].progress = 0.3
        processing_tasks[task_id].message = "PDF 파싱 중..."
        processing_tasks[task_id].updated_at = datetime.now()
        
        # PDF 처리
        result = pipeline.process_pdf(file_path, use_llm=use_llm)
        
        # 상태 업데이트: 완료
        processing_tasks[task_id].status = "completed"
        processing_tasks[task_id].progress = 1.0
        processing_tasks[task_id].message = "처리 완료!"
        processing_tasks[task_id].result = result
        processing_tasks[task_id].updated_at = datetime.now()
        
        # 임시 파일 삭제
        os.remove(file_path)
        
    except Exception as e:
        # 상태 업데이트: 오류
        processing_tasks[task_id].status = "error"
        processing_tasks[task_id].error = str(e)
        processing_tasks[task_id].message = f"처리 중 오류 발생: {e}"
        processing_tasks[task_id].updated_at = datetime.now()
        
        # 임시 파일 삭제
        if os.path.exists(file_path):
            os.remove(file_path)
        
        logger.error(f"PDF 처리 중 오류: {e}")

# API 엔드포인트
@app.on_event("startup")
async def startup_event():
    """앱 시작 시 초기화"""
    await initialize_pipeline()

@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {"message": "논문 표 추출기 API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """헬스 체크"""
    return {"status": "healthy", "pipeline_ready": pipeline is not None}

@app.post("/api/upload", response_model=ProcessingResponse)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    model_name: str = "gpt2",
    use_llm: bool = True
):
    """PDF 파일 업로드 및 처리 시작"""
    if not pipeline:
        raise HTTPException(status_code=500, detail="파이프라인이 초기화되지 않았습니다")
    
    # 파일 유효성 검사
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="PDF 파일만 업로드 가능합니다")
    
    # 고유 작업 ID 생성
    task_id = str(uuid.uuid4())
    
    # 임시 파일 저장
    temp_path = f"temp_{task_id}_{int(time.time())}.pdf"
    try:
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"파일 저장 실패: {e}")
    
    # 작업 상태 초기화
    processing_tasks[task_id] = ProcessingStatus(
        task_id=task_id,
        status="pending",
        progress=0.0,
        message="업로드 완료, 처리 대기 중...",
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    # 백그라운드 작업 시작
    background_tasks.add_task(process_pdf_task, task_id, temp_path, model_name, use_llm)
    
    return ProcessingResponse(
        task_id=task_id,
        message="파일 업로드 완료, 처리 시작"
    )

@app.get("/api/status/{task_id}", response_model=ProcessingStatus)
async def get_processing_status(task_id: str):
    """처리 상태 조회"""
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")
    
    return processing_tasks[task_id]

@app.get("/api/result/{task_id}")
async def get_processing_result(task_id: str):
    """처리 결과 조회"""
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")
    
    task = processing_tasks[task_id]
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="처리가 완료되지 않았습니다")
    
    return task.result

@app.get("/api/download/{task_id}")
async def download_result(task_id: str):
    """결과 JSON 파일 다운로드"""
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")
    
    task = processing_tasks[task_id]
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="처리가 완료되지 않았습니다")
    
    # JSON 파일 생성
    filename = f"extraction_results_{task_id}_{int(time.time())}.json"
    filepath = f"output/{filename}"
    
    os.makedirs("output", exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(task.result, f, ensure_ascii=False, indent=2)
    
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/json"
    )

@app.get("/api/models")
async def get_available_models():
    """사용 가능한 모델 목록"""
    return {
        "models": [
            {"id": "gpt2", "name": "GPT-2", "description": "기본 언어 모델"},
            {"id": "Qwen/Qwen2-0.5B-Instruct", "name": "Qwen2-0.5B", "description": "경량화된 Qwen 모델"}
        ]
    }

@app.delete("/api/task/{task_id}")
async def delete_task(task_id: str):
    """작업 삭제"""
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="작업을 찾을 수 없습니다")
    
    del processing_tasks[task_id]
    return {"message": "작업이 삭제되었습니다"}

# React 앱 서빙
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    """React 앱 서빙 (SPA 라우팅)"""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API 엔드포인트를 찾을 수 없습니다")
    
    # React 빌드 파일이 있는 경우
    react_build_path = Path("frontend/build/index.html")
    if react_build_path.exists():
        return FileResponse(react_build_path)
    else:
        return {"message": "React 앱이 빌드되지 않았습니다. /api 엔드포인트를 사용하세요."}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )