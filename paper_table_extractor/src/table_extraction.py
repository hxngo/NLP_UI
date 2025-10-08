#!/usr/bin/env python3
"""
표 구조 추출 및 텍스트 파싱 모듈
"""

import os
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import re
import json
from pathlib import Path

# 표 처리 라이브러리
import pandas as pd
import numpy as np

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TableExtractor:
    """표 구조 추출 및 분석 클래스"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        표 추출기 초기화
        
        Args:
            config: 설정 딕셔너리
        """
        self.config = config or {}
        
        # 단위 패턴 정의
        self.unit_patterns = {
            'percentage': r'(\d+\.?\d*)\s*%',
            'time': r'(\d+\.?\d*)\s*(ms|s|sec|min|hour|h)',
            'size': r'(\d+\.?\d*)\s*(KB|MB|GB|TB)',
            'accuracy': r'(\d+\.?\d*)\s*(%|acc|accuracy)',
            'score': r'(\d+\.?\d*)\s*(BLEU|ROUGE|F1|F-score)',
            'dimension': r'(\d+\.?\d*)\s*(x|×)\s*(\d+\.?\d*)',
        }
        
        # 메트릭 이름 매핑
        self.metric_mappings = {
            'accuracy': ['accuracy', 'acc', '정확도'],
            'precision': ['precision', 'prec', '정밀도'],
            'recall': ['recall', 'rec', '재현율'],
            'f1': ['f1', 'f-score', 'f-measure'],
            'bleu': ['bleu', 'bleu score'],
            'rouge': ['rouge', 'rouge-l', 'rouge-1', 'rouge-2'],
            'loss': ['loss', 'error', 'cost'],
            'time': ['time', 'runtime', 'duration', 'latency'],
            'performance': ['performance', 'perf', 'score', 'result'],
            'success_rate': ['success rate', 'success_rate', 'success'],
            'completion_rate': ['completion rate', 'completion_rate', 'completion'],
        }
    
    def extract_table_metrics(self, table_data: List[List[str]]) -> List[Dict[str, Any]]:
        """
        표에서 메트릭 정보 추출
        
        Args:
            table_data: 표 데이터 (2차원 리스트)
            
        Returns:
            추출된 메트릭 리스트
        """
        metrics = []
        
        if not table_data or len(table_data) < 2:
            return metrics
            
        # 헤더 분석
        headers = table_data[0]
        data_rows = table_data[1:]
        
        # 각 행에서 메트릭 추출
        for row_idx, row in enumerate(data_rows):
            if len(row) != len(headers):
                continue
                
            row_metrics = self._extract_row_metrics(headers, row, row_idx)
            metrics.extend(row_metrics)
            
        return metrics
    
    def _extract_row_metrics(self, headers: List[str], row: List[str], row_idx: int) -> List[Dict[str, Any]]:
        """행에서 메트릭 추출"""
        metrics = []
        
        for col_idx, (header, value) in enumerate(zip(headers, row)):
            if not value or not header:
                continue
                
            # 메트릭 이름 추출
            metric_name = self._extract_metric_name(header)
            if not metric_name:
                continue
                
            # 수치 및 단위 추출
            numeric_value, unit = self._extract_numeric_value(value)
            if numeric_value is None:
                continue
                
            metric = {
                'name': metric_name,
                'value': numeric_value,
                'unit': unit,
                'row_index': row_idx,
                'column_index': col_idx,
                'header': header,
                'raw_value': value,
                'confidence': self._calculate_confidence(header, value)
            }
            
            metrics.append(metric)
            
        return metrics
    
    def _extract_metric_name(self, header: str) -> Optional[str]:
        """헤더에서 메트릭 이름 추출"""
        if not header:
            return None
            
        header_lower = header.lower().strip()
        
        # 직접 매칭
        for metric, aliases in self.metric_mappings.items():
            for alias in aliases:
                if alias in header_lower:
                    return metric
                    
        # 패턴 매칭
        if re.search(r'(accuracy|acc)', header_lower):
            return 'accuracy'
        elif re.search(r'(precision|prec)', header_lower):
            return 'precision'
        elif re.search(r'(recall|rec)', header_lower):
            return 'recall'
        elif re.search(r'(f1|f-score)', header_lower):
            return 'f1'
        elif re.search(r'bleu', header_lower):
            return 'bleu'
        elif re.search(r'rouge', header_lower):
            return 'rouge'
        elif re.search(r'(loss|error)', header_lower):
            return 'loss'
        elif re.search(r'(time|runtime|latency)', header_lower):
            return 'time'
            
        return None
    
    def _extract_numeric_value(self, value: str) -> Tuple[Optional[float], Optional[str]]:
        """값에서 수치와 단위 추출"""
        if not value:
            return None, None
            
        value_str = str(value).strip()
        
        # 단위 패턴 검사
        for unit_type, pattern in self.unit_patterns.items():
            match = re.search(pattern, value_str, re.IGNORECASE)
            if match:
                numeric_part = match.group(1)
                try:
                    numeric_value = float(numeric_part)
                    unit = match.group(2) if len(match.groups()) > 1 else None
                    return numeric_value, unit
                except ValueError:
                    continue
                    
        # 단위 없는 숫자 검사
        numeric_match = re.search(r'(\d+\.?\d*)', value_str)
        if numeric_match:
            try:
                numeric_value = float(numeric_match.group(1))
                return numeric_value, None
            except ValueError:
                pass
                
        return None, None
    
    def _calculate_confidence(self, header: str, value: str) -> float:
        """메트릭 추출 신뢰도 계산"""
        confidence = 0.5  # 기본 신뢰도
        
        # 헤더가 명확한 메트릭 이름을 포함하는 경우
        if self._extract_metric_name(header):
            confidence += 0.3
            
        # 값이 명확한 숫자인 경우
        if self._extract_numeric_value(value)[0] is not None:
            confidence += 0.2
            
        return min(confidence, 1.0)
    
    def extract_hyperparameters(self, table_data: List[List[str]]) -> List[Dict[str, Any]]:
        """
        표에서 하이퍼파라미터 정보 추출
        
        Args:
            table_data: 표 데이터 (2차원 리스트)
            
        Returns:
            추출된 하이퍼파라미터 리스트
        """
        hyperparams = []
        
        if not table_data or len(table_data) < 2:
            return hyperparams
            
        headers = table_data[0]
        data_rows = table_data[1:]
        
        # 하이퍼파라미터 패턴
        hyperparam_patterns = {
            'learning_rate': r'(lr|learning.?rate|learning_rate)',
            'batch_size': r'(batch.?size|batch_size)',
            'epochs': r'(epochs?|epoch)',
            'dropout': r'(dropout)',
            'weight_decay': r'(weight.?decay|weight_decay|wd)',
            'optimizer': r'(optimizer|opt)',
            'model_size': r'(model.?size|model_size|parameters)',
            'hidden_size': r'(hidden.?size|hidden_size|d_model)',
            'layers': r'(layers?|depth)',
        }
        
        for row_idx, row in enumerate(data_rows):
            if len(row) != len(headers):
                continue
                
            for col_idx, (header, value) in enumerate(zip(headers, row)):
                if not value or not header:
                    continue
                    
                # 하이퍼파라미터 이름 추출
                param_name = self._extract_hyperparam_name(header, hyperparam_patterns)
                if not param_name:
                    continue
                    
                # 값 추출
                param_value = self._extract_hyperparam_value(value)
                if param_value is None:
                    continue
                    
                hyperparam = {
                    'name': param_name,
                    'value': param_value,
                    'row_index': row_idx,
                    'column_index': col_idx,
                    'header': header,
                    'raw_value': value,
                    'confidence': self._calculate_hyperparam_confidence(header, value)
                }
                
                hyperparams.append(hyperparam)
                
        return hyperparams
    
    def _extract_hyperparam_name(self, header: str, patterns: Dict[str, str]) -> Optional[str]:
        """헤더에서 하이퍼파라미터 이름 추출"""
        if not header:
            return None
            
        header_lower = header.lower().strip()
        
        for param_name, pattern in patterns.items():
            if re.search(pattern, header_lower, re.IGNORECASE):
                return param_name
                
        return None
    
    def _extract_hyperparam_value(self, value: str) -> Union[str, float, int, None]:
        """하이퍼파라미터 값 추출"""
        if not value:
            return None
            
        value_str = str(value).strip()
        
        # 숫자 값 시도
        try:
            if '.' in value_str:
                return float(value_str)
            else:
                return int(value_str)
        except ValueError:
            pass
            
        # 문자열 값 (optimizer 등)
        return value_str
    
    def _calculate_hyperparam_confidence(self, header: str, value: str) -> float:
        """하이퍼파라미터 추출 신뢰도 계산"""
        confidence = 0.5  # 기본 신뢰도
        
        # 헤더가 명확한 하이퍼파라미터 이름을 포함하는 경우
        if self._extract_hyperparam_name(header, {}):
            confidence += 0.3
            
        # 값이 유효한 경우
        if self._extract_hyperparam_value(value) is not None:
            confidence += 0.2
            
        return min(confidence, 1.0)
    
    def validate_table_consistency(self, table_data: List[List[str]]) -> Dict[str, Any]:
        """
        표 데이터 일관성 검증
        
        Args:
            table_data: 표 데이터 (2차원 리스트)
            
        Returns:
            검증 결과
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        if not table_data:
            validation_result['is_valid'] = False
            validation_result['errors'].append("표 데이터가 비어있습니다")
            return validation_result
            
        # 행 길이 일관성 검사
        expected_columns = len(table_data[0])
        for row_idx, row in enumerate(table_data):
            if len(row) != expected_columns:
                validation_result['warnings'].append(
                    f"행 {row_idx + 1}: 예상 열 수 {expected_columns}, 실제 {len(row)}"
                )
                
        # 숫자 열 합계 검사
        numeric_columns = self._find_numeric_columns(table_data)
        for col_idx in numeric_columns:
            column_values = [row[col_idx] for row in table_data[1:] if col_idx < len(row)]
            numeric_values = []
            
            for value in column_values:
                numeric_val, _ = self._extract_numeric_value(value)
                if numeric_val is not None:
                    numeric_values.append(numeric_val)
                    
            if len(numeric_values) > 1:
                # 합계가 100%에 가까운지 검사 (퍼센트 열의 경우)
                if abs(sum(numeric_values) - 100.0) < 0.1:
                    validation_result['suggestions'].append(
                        f"열 {col_idx + 1}: 합계가 100%에 가까움 (정확도 검증 필요)"
                    )
                    
        return validation_result
    
    def _find_numeric_columns(self, table_data: List[List[str]]) -> List[int]:
        """숫자 열 인덱스 찾기"""
        if not table_data or not table_data[0]:
            return []
            
        numeric_columns = []
        num_columns = len(table_data[0])
        
        for col_idx in range(num_columns):
            column_values = [row[col_idx] for row in table_data if col_idx < len(row)]
            numeric_count = 0
            
            for value in column_values:
                if self._extract_numeric_value(value)[0] is not None:
                    numeric_count += 1
                    
            if numeric_count > len(column_values) * 0.7:  # 70% 이상이 숫자
                numeric_columns.append(col_idx)
                
        return numeric_columns
    
    def convert_to_structured_format(self, table_data: List[List[str]], 
                                   table_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        표 데이터를 구조화된 형식으로 변환
        
        Args:
            table_data: 표 데이터
            table_info: 표 정보 (페이지 번호, 위치 등)
            
        Returns:
            구조화된 표 데이터
        """
        structured_table = {
            'table_id': f"table_{table_info.get('page_number', 1)}_{table_info.get('table_index', 0)}",
            'page_number': table_info.get('page_number', 1),
            'table_index': table_info.get('table_index', 0),
            'bbox': table_info.get('bbox'),
            'confidence': table_info.get('confidence', 1.0),
            'structure': self.extract_table_structure(table_data),
            'metrics': self.extract_table_metrics(table_data),
            'hyperparameters': self.extract_hyperparameters(table_data),
            'validation': self.validate_table_consistency(table_data),
            'raw_data': table_data
        }
        
        return structured_table
    
    def extract_table_structure(self, table_data: List[List[str]]) -> Dict[str, Any]:
        """표 구조 분석"""
        if not table_data or not table_data[0]:
            return {}
            
        structure = {
            'rows': len(table_data),
            'columns': len(table_data[0]),
            'headers': table_data[0] if table_data else [],
            'data_rows': table_data[1:] if len(table_data) > 1 else [],
            'column_types': self._detect_column_types(table_data),
            'has_merged_cells': self._detect_merged_cells(table_data)
        }
        
        return structure
    
    def _detect_column_types(self, table_data: List[List[str]]) -> List[str]:
        """열의 데이터 타입 검출"""
        if not table_data or not table_data[0]:
            return []
            
        column_types = []
        num_columns = len(table_data[0])
        
        for col_idx in range(num_columns):
            column_values = [row[col_idx] for row in table_data if col_idx < len(row)]
            
            # 숫자 패턴 검출
            numeric_count = 0
            for value in column_values:
                if self._extract_numeric_value(value)[0] is not None:
                    numeric_count += 1
                    
            if numeric_count > len(column_values) * 0.7:
                column_types.append('numeric')
            else:
                column_types.append('text')
                
        return column_types
    
    def _detect_merged_cells(self, table_data: List[List[str]]) -> bool:
        """병합 셀 검출 (기본 구현)"""
        if not table_data:
            return False
            
        # 빈 셀이 많은 경우 병합 셀 가능성
        empty_cell_count = 0
        total_cells = 0
        
        for row in table_data:
            for cell in row:
                total_cells += 1
                if not cell or cell.strip() == '':
                    empty_cell_count += 1
                    
        return empty_cell_count > total_cells * 0.1  # 10% 이상이 빈 셀

def main():
    """테스트용 메인 함수"""
    extractor = TableExtractor()
    
    # 테스트용 표 데이터
    test_table = [
        ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
        ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
        ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%'],
        ['GPT-2', '82.1%', '81.5%', '82.7%', '82.1%']
    ]
    
    # 메트릭 추출 테스트
    metrics = extractor.extract_table_metrics(test_table)
    print(f"추출된 메트릭: {len(metrics)}개")
    for metric in metrics:
        print(f"  {metric['name']}: {metric['value']} {metric['unit'] or ''}")
    
    # 하이퍼파라미터 추출 테스트
    hyperparams = extractor.extract_hyperparameters(test_table)
    print(f"추출된 하이퍼파라미터: {len(hyperparams)}개")
    
    # 구조화된 형식으로 변환
    table_info = {'page_number': 1, 'table_index': 0}
    structured = extractor.convert_to_structured_format(test_table, table_info)
    print(f"구조화된 표: {structured['table_id']}")

if __name__ == "__main__":
    main()
