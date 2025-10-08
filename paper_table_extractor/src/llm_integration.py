#!/usr/bin/env python3
"""
LLM 통합 모듈 - Qwen 모델을 사용한 구조화된 JSON 생성
"""

import os
import logging
from typing import List, Dict, Any, Optional, Union
import json
import torch
from pathlib import Path

# LLM 관련 라이브러리
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM, 
    BitsAndBytesConfig,
    pipeline
)
from peft import PeftModel, PeftConfig
import bitsandbytes

# 스키마 검증
try:
    from .schema import PaperSchema, Experiment, Metric, Hyperparameters
except ImportError:
    # 스키마 import 실패시 기본 클래스 사용
    PaperSchema = None
    Experiment = None
    Metric = None
    Hyperparameters = None

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LLMTableProcessor:
    """LLM을 사용한 표 데이터 처리 클래스"""
    
    def __init__(self, model_name: str = "gpt2", config: Optional[Dict[str, Any]] = None):
        """
        LLM 프로세서 초기화
        
        Args:
            model_name: 사용할 모델 이름
            config: 설정 딕셔너리
        """
        self.model_name = model_name
        self.config = config or {}
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # 모델 및 토크나이저
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        
        # 프롬프트 템플릿
        self.prompt_template = self._create_prompt_template()
        
        logger.info(f"LLM 프로세서 초기화: {model_name}, 디바이스: {self.device}")
    
    def load_model(self, use_quantization: bool = True):
        """
        모델 로딩
        
        Args:
            use_quantization: 4bit 양자화 사용 여부
        """
        try:
            logger.info(f"모델 로딩 시작: {self.model_name}")
            
            # 토크나이저 로딩
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            
            # pad_token 설정
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # 양자화 설정
            quantization_config = None
            if use_quantization and self.device == "cuda":
                quantization_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True,
                    bnb_4bit_compute_dtype=torch.bfloat16
                )
            
            # 모델 로딩
            model_kwargs = {
                "torch_dtype": torch.float16 if self.device == "cuda" else torch.float32,
                "device_map": "auto" if self.device == "cuda" else None,
            }
            
            if quantization_config:
                model_kwargs["quantization_config"] = quantization_config
            
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                **model_kwargs
            )
            
            # 파이프라인 생성
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            logger.info("모델 로딩 완료")
            
        except Exception as e:
            logger.error(f"모델 로딩 실패: {e}")
            raise
    
    def _create_prompt_template(self) -> str:
        """프롬프트 템플릿 생성"""
        template = """
다음은 학술 논문의 표 데이터입니다. 이 표에서 실험 결과, 메트릭, 하이퍼파라미터를 추출하여 구조화된 JSON 형식으로 변환해주세요.

표 데이터:
{table_data}

다음 JSON 스키마에 맞춰 응답해주세요:
{{
    "experiments": [
        {{
            "experiment_id": "exp_1",
            "model_name": "모델명",
            "dataset": "데이터셋명",
            "metrics": [
                {{
                    "name": "accuracy",
                    "value": 85.2,
                    "unit": "%",
                    "provenance": {{
                        "table_id": "table_1",
                        "row_index": 1,
                        "column_index": 2
                    }}
                }}
            ],
            "hyperparameters": [
                {{
                    "name": "learning_rate",
                    "value": 0.001,
                    "provenance": {{
                        "table_id": "table_1",
                        "row_index": 1,
                        "column_index": 3
                    }}
                }}
            ]
        }}
    ]
}}

응답은 JSON 형식으로만 제공해주세요:
"""
        return template
    
    def process_table(self, table_data: List[List[str]], 
                     table_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        표 데이터를 LLM으로 처리하여 구조화된 JSON 생성
        
        Args:
            table_data: 표 데이터 (2차원 리스트)
            table_info: 표 정보
            
        Returns:
            구조화된 JSON 데이터
        """
        if not self.pipeline:
            raise RuntimeError("모델이 로딩되지 않았습니다. load_model()을 먼저 호출하세요.")
        
        try:
            # 표 데이터를 문자열로 변환
            table_str = self._format_table_as_string(table_data)
            
            # 프롬프트 생성
            prompt = self.prompt_template.format(table_data=table_str)
            
            # LLM 추론
            response = self._generate_response(prompt)
            
            # JSON 파싱
            structured_data = self._parse_json_response(response)
            
            # 스키마 검증
            validated_data = self._validate_schema(structured_data, table_info)
            
            return validated_data
            
        except Exception as e:
            logger.error(f"표 처리 중 오류: {e}")
            raise
    
    def _format_table_as_string(self, table_data: List[List[str]]) -> str:
        """표 데이터를 문자열로 포맷팅"""
        if not table_data:
            return ""
        
        # 헤더와 데이터 분리
        headers = table_data[0] if table_data else []
        rows = table_data[1:] if len(table_data) > 1 else []
        
        # 표 형태로 포맷팅
        table_str = " | ".join(headers) + "\n"
        table_str += " | ".join(["---"] * len(headers)) + "\n"
        
        for row in rows:
            table_str += " | ".join(str(cell) for cell in row) + "\n"
        
        return table_str
    
    def _generate_response(self, prompt: str, max_length: int = 1024) -> str:
        """LLM으로 응답 생성"""
        try:
            # 생성 파라미터
            generation_kwargs = {
                "max_length": max_length,
                "do_sample": True,
                "temperature": 0.7,
                "top_p": 0.9,
                "top_k": 50,
                "repetition_penalty": 1.1,
                "pad_token_id": self.tokenizer.eos_token_id
            }
            
            # 응답 생성
            response = self.pipeline(prompt, **generation_kwargs)
            
            # 생성된 텍스트 추출
            generated_text = response[0]['generated_text']
            
            # 프롬프트 부분 제거
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):]
            
            return generated_text.strip()
            
        except Exception as e:
            logger.error(f"응답 생성 중 오류: {e}")
            raise
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """LLM 응답에서 JSON 파싱"""
        try:
            # JSON 부분 추출
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("JSON 형식을 찾을 수 없습니다")
            
            json_str = response[json_start:json_end]
            
            # JSON 파싱
            parsed_data = json.loads(json_str)
            
            return parsed_data
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON 파싱 오류: {e}")
            logger.error(f"응답 텍스트: {response}")
            raise
        except Exception as e:
            logger.error(f"응답 파싱 중 오류: {e}")
            raise
    
    def _validate_schema(self, data: Dict[str, Any], table_info: Dict[str, Any]) -> Dict[str, Any]:
        """스키마 검증 및 보정"""
        try:
            # 기본 구조 확인
            if 'experiments' not in data:
                data['experiments'] = []
            
            # 각 실험 데이터 검증
            validated_experiments = []
            for exp_data in data['experiments']:
                validated_exp = self._validate_experiment(exp_data, table_info)
                validated_experiments.append(validated_exp)
            
            data['experiments'] = validated_experiments
            
            return data
            
        except Exception as e:
            logger.error(f"스키마 검증 중 오류: {e}")
            raise
    
    def _validate_experiment(self, exp_data: Dict[str, Any], table_info: Dict[str, Any]) -> Dict[str, Any]:
        """실험 데이터 검증"""
        # 필수 필드 확인
        if 'experiment_id' not in exp_data:
            exp_data['experiment_id'] = f"exp_{table_info.get('table_index', 0)}"
        
        if 'model_name' not in exp_data:
            exp_data['model_name'] = "Unknown"
        
        if 'dataset' not in exp_data:
            exp_data['dataset'] = "Unknown"
        
        # 메트릭 검증
        if 'metrics' not in exp_data:
            exp_data['metrics'] = []
        
        validated_metrics = []
        for metric_data in exp_data['metrics']:
            validated_metric = self._validate_metric(metric_data, table_info)
            validated_metrics.append(validated_metric)
        
        exp_data['metrics'] = validated_metrics
        
        # 하이퍼파라미터 검증
        if 'hyperparameters' not in exp_data:
            exp_data['hyperparameters'] = []
        
        validated_hyperparams = []
        for hyperparam_data in exp_data['hyperparameters']:
            validated_hyperparam = self._validate_hyperparameter(hyperparam_data, table_info)
            validated_hyperparams.append(validated_hyperparam)
        
        exp_data['hyperparameters'] = validated_hyperparams
        
        return exp_data
    
    def _validate_metric(self, metric_data: Dict[str, Any], table_info: Dict[str, Any]) -> Dict[str, Any]:
        """메트릭 데이터 검증"""
        # 필수 필드 확인
        if 'name' not in metric_data:
            metric_data['name'] = "unknown"
        
        if 'value' not in metric_data:
            metric_data['value'] = 0.0
        
        # provenance 추가
        if 'provenance' not in metric_data:
            metric_data['provenance'] = {
                'table_id': f"table_{table_info.get('page_number', 1)}_{table_info.get('table_index', 0)}",
                'row_index': 0,
                'column_index': 0
            }
        
        return metric_data
    
    def _validate_hyperparameter(self, hyperparam_data: Dict[str, Any], table_info: Dict[str, Any]) -> Dict[str, Any]:
        """하이퍼파라미터 데이터 검증"""
        # 필수 필드 확인
        if 'name' not in hyperparam_data:
            hyperparam_data['name'] = "unknown"
        
        if 'value' not in hyperparam_data:
            hyperparam_data['value'] = "unknown"
        
        # provenance 추가
        if 'provenance' not in hyperparam_data:
            hyperparam_data['provenance'] = {
                'table_id': f"table_{table_info.get('page_number', 1)}_{table_info.get('table_index', 0)}",
                'row_index': 0,
                'column_index': 0
            }
        
        return hyperparam_data
    
    def process_multiple_tables(self, tables_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        여러 표를 한 번에 처리
        
        Args:
            tables_data: 표 데이터 리스트
            
        Returns:
            통합된 구조화된 데이터
        """
        all_experiments = []
        
        for table_data in tables_data:
            try:
                table_info = {
                    'page_number': table_data.get('page_number', 1),
                    'table_index': table_data.get('table_index', 0)
                }
                
                result = self.process_table(table_data['data'], table_info)
                
                if 'experiments' in result:
                    all_experiments.extend(result['experiments'])
                    
            except Exception as e:
                logger.error(f"표 처리 중 오류 (페이지 {table_data.get('page_number', '?')}): {e}")
                continue
        
        return {
            'experiments': all_experiments,
            'total_tables_processed': len(tables_data),
            'successful_tables': len(all_experiments)
        }
    
    def save_results(self, results: Dict[str, Any], output_path: str):
        """결과를 JSON 파일로 저장"""
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"결과 저장 완료: {output_path}")
            
        except Exception as e:
            logger.error(f"결과 저장 중 오류: {e}")
            raise

def main():
    """테스트용 메인 함수"""
    # LLM 프로세서 초기화
    processor = LLMTableProcessor("gpt2")
    
    try:
        # 모델 로딩
        processor.load_model(use_quantization=False)  # CPU에서는 양자화 비활성화
        
        # 테스트용 표 데이터
        test_table = [
            ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
            ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
            ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%']
        ]
        
        table_info = {'page_number': 1, 'table_index': 0}
        
        # 표 처리
        result = processor.process_table(test_table, table_info)
        
        print("처리 결과:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
        # 결과 저장
        processor.save_results(result, "output/llm_processed_results.json")
        
    except Exception as e:
        print(f"오류 발생: {e}")

if __name__ == "__main__":
    main()
