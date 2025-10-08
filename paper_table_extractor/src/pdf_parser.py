#!/usr/bin/env python3
"""
PDF 파싱 및 표 검출 모듈
"""

import os
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import json

# PDF 처리 라이브러리
import pdfplumber
import fitz  # PyMuPDF
from pdfminer.high_level import extract_text
from pdfminer.layout import LAParams

# 이미지 처리
import cv2
import numpy as np
from PIL import Image

# 레이아웃 분석 (기본 구현)
import re

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PDFParser:
    """PDF 파싱 및 표 검출 클래스"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        PDF 파서 초기화
        
        Args:
            config: 설정 딕셔너리
        """
        self.config = config or {}
        self.supported_formats = ['.pdf']
        
    def parse_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        PDF 파일을 파싱하여 텍스트, 표, 이미지 정보를 추출
        
        Args:
            pdf_path: PDF 파일 경로
            
        Returns:
            파싱된 데이터 딕셔너리
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {pdf_path}")
            
        logger.info(f"PDF 파싱 시작: {pdf_path}")
        
        # 결과 저장용 딕셔너리
        result = {
            'file_path': pdf_path,
            'file_name': os.path.basename(pdf_path),
            'pages': [],
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        try:
            # pdfplumber로 표 추출
            tables_data = self._extract_tables_with_pdfplumber(pdf_path)
            result['tables'] = tables_data
            
            # PyMuPDF로 페이지별 정보 추출
            pages_data = self._extract_pages_with_pymupdf(pdf_path)
            result['pages'] = pages_data
            
            # 메타데이터 추출
            metadata = self._extract_metadata(pdf_path)
            result['metadata'] = metadata
            
            logger.info(f"PDF 파싱 완료: {len(pages_data)}페이지, {len(tables_data)}개 표")
            
        except Exception as e:
            logger.error(f"PDF 파싱 중 오류 발생: {e}")
            raise
            
        return result
    
    def _extract_tables_with_pdfplumber(self, pdf_path: str) -> List[Dict[str, Any]]:
        """pdfplumber를 사용하여 표 추출"""
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # 표 추출
                    page_tables = page.extract_tables()
                    
                    for table_idx, table in enumerate(page_tables):
                        if table and len(table) > 0:
                            table_data = {
                                'page_number': page_num,
                                'table_index': table_idx,
                                'rows': len(table),
                                'columns': len(table[0]) if table[0] else 0,
                                'data': table,
                                'bbox': None,  # pdfplumber는 bbox 정보를 직접 제공하지 않음
                                'confidence': 1.0  # pdfplumber는 높은 신뢰도
                            }
                            tables.append(table_data)
                            
        except Exception as e:
            logger.error(f"pdfplumber 표 추출 중 오류: {e}")
            
        return tables
    
    def _extract_pages_with_pymupdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """PyMuPDF를 사용하여 페이지별 정보 추출"""
        pages = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # 텍스트 추출
                text = page.get_text()
                
                # 텍스트 블록 추출 (좌표 정보 포함)
                text_blocks = page.get_text("dict")
                
                # 이미지 추출
                image_list = page.get_images()
                
                page_data = {
                    'page_number': page_num + 1,
                    'text': text,
                    'text_blocks': text_blocks,
                    'images': image_list,
                    'width': page.rect.width,
                    'height': page.rect.height
                }
                
                pages.append(page_data)
                
            doc.close()
            
        except Exception as e:
            logger.error(f"PyMuPDF 페이지 추출 중 오류: {e}")
            
        return pages
    
    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """PDF 메타데이터 추출"""
        metadata = {}
        
        try:
            doc = fitz.open(pdf_path)
            metadata = doc.metadata
            doc.close()
            
        except Exception as e:
            logger.error(f"메타데이터 추출 중 오류: {e}")
            
        return metadata
    
    def detect_table_regions(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        표 영역 검출 (기본 구현)
        향후 LayoutLMv3나 Detectron2로 개선 예정
        """
        table_regions = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # 간단한 표 검출 로직 (텍스트 패턴 기반)
                text = page.get_text()
                
                # 표로 보이는 패턴 검출
                table_patterns = self._find_table_patterns(text)
                
                for pattern in table_patterns:
                    region = {
                        'page_number': page_num + 1,
                        'pattern': pattern,
                        'confidence': 0.7,  # 기본 신뢰도
                        'bbox': None  # 향후 좌표 정보 추가
                    }
                    table_regions.append(region)
                    
            doc.close()
            
        except Exception as e:
            logger.error(f"표 영역 검출 중 오류: {e}")
            
        return table_regions
    
    def _find_table_patterns(self, text: str) -> List[str]:
        """텍스트에서 표 패턴 찾기"""
        patterns = []
        
        # 간단한 표 패턴들
        table_indicators = [
            r'\|\s*.*\s*\|',  # 파이프로 구분된 표
            r'\s+\d+\.\d+\s+',  # 숫자 패턴
            r'Table\s+\d+',  # "Table 1" 패턴
            r'Figure\s+\d+',  # "Figure 1" 패턴
        ]
        
        for pattern in table_indicators:
            matches = re.findall(pattern, text, re.IGNORECASE)
            patterns.extend(matches)
            
        return patterns
    
    def extract_table_structure(self, table_data: List[List[str]]) -> Dict[str, Any]:
        """
        표 구조 분석 및 추출
        
        Args:
            table_data: 표 데이터 (2차원 리스트)
            
        Returns:
            표 구조 정보
        """
        if not table_data or not table_data[0]:
            return {}
            
        structure = {
            'rows': len(table_data),
            'columns': len(table_data[0]),
            'headers': table_data[0] if table_data else [],
            'data_rows': table_data[1:] if len(table_data) > 1 else [],
            'merged_cells': [],  # 향후 병합 셀 검출 로직 추가
            'column_types': self._detect_column_types(table_data)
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
                if re.match(r'^-?\d+\.?\d*$', str(value).strip()):
                    numeric_count += 1
                    
            if numeric_count > len(column_values) * 0.7:
                column_types.append('numeric')
            else:
                column_types.append('text')
                
        return column_types
    
    def save_results(self, results: Dict[str, Any], output_path: str):
        """결과를 JSON 파일로 저장"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"결과 저장 완료: {output_path}")
        except Exception as e:
            logger.error(f"결과 저장 중 오류: {e}")
            raise

def main():
    """테스트용 메인 함수"""
    parser = PDFParser()
    
    # 테스트용 PDF 파일 경로 (실제 파일이 있을 때 사용)
    test_pdf = "data/sample.pdf"
    
    if os.path.exists(test_pdf):
        try:
            results = parser.parse_pdf(test_pdf)
            print(f"파싱 결과: {len(results['pages'])}페이지, {len(results['tables'])}개 표")
            
            # 결과 저장
            output_path = "output/parsed_results.json"
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            parser.save_results(results, output_path)
            
        except Exception as e:
            print(f"오류 발생: {e}")
    else:
        print(f"테스트 파일이 없습니다: {test_pdf}")

if __name__ == "__main__":
    main()
