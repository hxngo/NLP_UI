#!/usr/bin/env python3
"""
논문 표 추출을 위한 JSON 스키마 정의
"""

from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum
import re

class TaskType(str, Enum):
    """논문 작업 유형"""
    MACHINE_TRANSLATION = "machine_translation"
    IMAGE_CLASSIFICATION = "image_classification"
    NATURAL_LANGUAGE_PROCESSING = "natural_language_processing"
    COMPUTER_VISION = "computer_vision"
    SPEECH_RECOGNITION = "speech_recognition"
    REINFORCEMENT_LEARNING = "reinforcement_learning"
    GENERATIVE_MODEL = "generative_model"
    OTHER = "other"

class MetricType(str, Enum):
    """메트릭 유형"""
    ACCURACY = "accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1_SCORE = "f1_score"
    BLEU = "bleu"
    ROUGE = "rouge"
    METEOR = "meteor"
    WER = "wer"
    CER = "cer"
    MAP = "map"
    NDCG = "ndcg"
    PPL = "perplexity"
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    MEMORY = "memory"
    OTHER = "other"

class SplitType(str, Enum):
    """데이터 분할 유형"""
    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"
    DEV = "dev"
    UNKNOWN = "unknown"

class Metric(BaseModel):
    """메트릭 정보"""
    name: str = Field(..., description="메트릭 이름")
    value: float = Field(..., description="메트릭 값")
    unit: Optional[str] = Field(None, description="단위 (예: %, ms, tokens/sec)")
    split: SplitType = Field(SplitType.UNKNOWN, description="데이터 분할")
    metric_type: Optional[MetricType] = Field(None, description="메트릭 유형")
    
    @field_validator('value')
    @classmethod
    def validate_value(cls, v):
        if not isinstance(v, (int, float)):
            raise ValueError('메트릭 값은 숫자여야 합니다')
        return float(v)
    
    @field_validator('unit')
    @classmethod
    def validate_unit(cls, v):
        if v is not None:
            # 일반적인 단위 패턴 검증
            unit_patterns = [
                r'^%$',  # 퍼센트
                r'^ms$',  # 밀리초
                r'^s$',   # 초
                r'^tokens/sec$',  # 토큰/초
                r'^MB$',  # 메가바이트
                r'^GB$',  # 기가바이트
                r'^BLEU$',  # BLEU 점수
                r'^ROUGE-[0-9]+$',  # ROUGE 점수
            ]
            if not any(re.match(pattern, v) for pattern in unit_patterns):
                # 알려지지 않은 단위도 허용 (경고만)
                pass
        return v

class Hyperparameter(BaseModel):
    """하이퍼파라미터 정보"""
    name: str = Field(..., description="하이퍼파라미터 이름")
    value: Union[str, int, float, bool] = Field(..., description="하이퍼파라미터 값")
    description: Optional[str] = Field(None, description="설명")

class Experiment(BaseModel):
    """실험 정보"""
    task: TaskType = Field(..., description="작업 유형")
    dataset: str = Field(..., description="데이터셋 이름")
    model: str = Field(..., description="모델 이름")
    hyperparams: List[Hyperparameter] = Field(default_factory=list, description="하이퍼파라미터 목록")
    metrics: List[Metric] = Field(..., description="메트릭 목록")
    
    @field_validator('metrics')
    @classmethod
    def validate_metrics(cls, v):
        if not v:
            raise ValueError('최소 하나의 메트릭이 필요합니다')
        return v

class TableProvenance(BaseModel):
    """표 출처 정보"""
    page: int = Field(..., description="페이지 번호")
    table_index_on_page: int = Field(..., description="페이지 내 표 인덱스")
    cells_maybe_ambiguous: List[str] = Field(default_factory=list, description="애매한 셀들")
    confidence_score: Optional[float] = Field(None, description="신뢰도 점수 (0-1)")
    
    @field_validator('confidence_score')
    @classmethod
    def validate_confidence(cls, v):
        if v is not None and not (0 <= v <= 1):
            raise ValueError('신뢰도 점수는 0-1 사이여야 합니다')
        return v

class ExtractedTable(BaseModel):
    """추출된 표 정보"""
    paper_id: str = Field(..., description="논문 ID")
    experiment: Experiment = Field(..., description="실험 정보")
    table_provenance: TableProvenance = Field(..., description="표 출처 정보")
    raw_table_data: Optional[Dict[str, Any]] = Field(None, description="원본 표 데이터")
    extraction_timestamp: Optional[str] = Field(None, description="추출 시간")
    
    class Config:
        json_encoders = {
            # 필요시 커스텀 인코더 추가
        }

class TableExtractionResult(BaseModel):
    """표 추출 결과"""
    success: bool = Field(..., description="추출 성공 여부")
    tables: List[ExtractedTable] = Field(default_factory=list, description="추출된 표 목록")
    error_message: Optional[str] = Field(None, description="오류 메시지")
    processing_time: Optional[float] = Field(None, description="처리 시간 (초)")
    
    @field_validator('tables')
    @classmethod
    def validate_tables(cls, v):
        if not v:
            raise ValueError('최소 하나의 표가 필요합니다')
        return v

# 스키마 검증 함수들
def validate_extracted_table(table_data: Dict[str, Any]) -> ExtractedTable:
    """추출된 표 데이터 검증"""
    try:
        return ExtractedTable(**table_data)
    except Exception as e:
        raise ValueError(f"표 데이터 검증 실패: {e}")

def validate_metric_data(metric_data: Dict[str, Any]) -> Metric:
    """메트릭 데이터 검증"""
    try:
        return Metric(**metric_data)
    except Exception as e:
        raise ValueError(f"메트릭 데이터 검증 실패: {e}")

def validate_experiment_data(experiment_data: Dict[str, Any]) -> Experiment:
    """실험 데이터 검증"""
    try:
        return Experiment(**experiment_data)
    except Exception as e:
        raise ValueError(f"실험 데이터 검증 실패: {e}")

# 예시 데이터
EXAMPLE_TABLE_DATA = {
    "paper_id": "arXiv:2106.xxxx",
    "experiment": {
        "task": "machine_translation",
        "dataset": "WMT14 En-De",
        "model": "Transformer-base",
        "hyperparams": [
            {"name": "learning_rate", "value": 0.0005, "description": "학습률"},
            {"name": "batch_size", "value": 4096, "description": "배치 크기"},
            {"name": "dropout", "value": 0.1, "description": "드롭아웃 비율"}
        ],
        "metrics": [
            {"name": "BLEU", "value": 27.3, "unit": "BLEU", "split": "test", "metric_type": "bleu"},
            {"name": "Latency", "value": 85.1, "unit": "ms", "split": "test", "metric_type": "latency"}
        ]
    },
    "table_provenance": {
        "page": 5,
        "table_index_on_page": 1,
        "cells_maybe_ambiguous": ["row3-col2"],
        "confidence_score": 0.95
    }
}

if __name__ == "__main__":
    # 스키마 테스트
    print("🔍 JSON 스키마 테스트...")
    
    try:
        # 예시 데이터 검증
        table = validate_extracted_table(EXAMPLE_TABLE_DATA)
        print("✅ 스키마 검증 성공!")
        print(f"   논문 ID: {table.paper_id}")
        print(f"   작업: {table.experiment.task}")
        print(f"   데이터셋: {table.experiment.dataset}")
        print(f"   메트릭 수: {len(table.experiment.metrics)}")
        
        # JSON 직렬화 테스트
        json_data = table.model_dump_json(indent=2)
        print("✅ JSON 직렬화 성공!")
        
    except Exception as e:
        print(f"❌ 스키마 테스트 실패: {e}")