#!/usr/bin/env python3
"""
논문 표 추출 통합 파이프라인
"""

import os
import logging
from typing import List, Dict, Any, Optional, Union
import json
from pathlib import Path
import time

# 내부 모듈
from .pdf_parser import PDFParser
from .table_extraction import TableExtractor
from .llm_integration import LLMTableProcessor
try:
    from .schema import PaperSchema
except ImportError:
    PaperSchema = None

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PaperTableExtractionPipeline:
    """논문 표 추출 통합 파이프라인"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        파이프라인 초기화
        
        Args:
            config: 설정 딕셔너리
        """
        self.config = config or {}
        
        # 컴포넌트 초기화
        self.pdf_parser = PDFParser(self.config.get('pdf_parser', {}))
        self.table_extractor = TableExtractor(self.config.get('table_extractor', {}))
        self.llm_processor = None  # 필요시 초기화
        
        # 출력 디렉토리 설정
        self.output_dir = Path(self.config.get('output_dir', 'output'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("논문 표 추출 파이프라인 초기화 완료")
    
    def initialize_llm(self, model_name: str = "gpt2", use_quantization: bool = True):
        """
        LLM 프로세서 초기화
        
        Args:
            model_name: 사용할 모델 이름
            use_quantization: 양자화 사용 여부
        """
        try:
            self.llm_processor = LLMTableProcessor(model_name, self.config.get('llm', {}))
            self.llm_processor.load_model(use_quantization=use_quantization)
            logger.info(f"LLM 프로세서 초기화 완료: {model_name}")
        except Exception as e:
            logger.error(f"LLM 프로세서 초기화 실패: {e}")
            raise
    
    def process_pdf(self, pdf_path: str, use_llm: bool = True) -> Dict[str, Any]:
        """
        PDF 파일 처리
        
        Args:
            pdf_path: PDF 파일 경로
            use_llm: LLM 사용 여부
            
        Returns:
            처리 결과
        """
        start_time = time.time()
        
        try:
            logger.info(f"PDF 처리 시작: {pdf_path}")
            
            # 1단계: PDF 파싱
            logger.info("1단계: PDF 파싱 및 표 검출")
            pdf_data = self.pdf_parser.parse_pdf(pdf_path)
            
            # 2단계: 표 구조 추출
            logger.info("2단계: 표 구조 추출 및 분석")
            structured_tables = []
            
            for table_data in pdf_data['tables']:
                table_info = {
                    'page_number': table_data['page_number'],
                    'table_index': table_data['table_index'],
                    'bbox': table_data.get('bbox'),
                    'confidence': table_data.get('confidence', 1.0)
                }
                
                structured_table = self.table_extractor.convert_to_structured_format(
                    table_data['data'], table_info
                )
                structured_tables.append(structured_table)
            
            # 3단계: LLM 처리 (선택사항)
            llm_results = None
            if use_llm and self.llm_processor:
                logger.info("3단계: LLM을 통한 구조화된 JSON 생성")
                llm_results = self.llm_processor.process_multiple_tables(pdf_data['tables'])
            elif use_llm and not self.llm_processor:
                logger.warning("LLM 프로세서가 초기화되지 않았습니다. 기본 추출만 수행합니다.")
            
            # 4단계: 결과 통합
            logger.info("4단계: 결과 통합 및 검증")
            final_result = self._integrate_results(
                pdf_data, structured_tables, llm_results, pdf_path
            )
            
            # 5단계: 결과 저장
            logger.info("5단계: 결과 저장")
            self._save_results(final_result, pdf_path)
            
            processing_time = time.time() - start_time
            logger.info(f"PDF 처리 완료: {processing_time:.2f}초")
            
            return final_result
            
        except Exception as e:
            logger.error(f"PDF 처리 중 오류: {e}")
            raise
    
    def _integrate_results(self, pdf_data: Dict[str, Any], 
                          structured_tables: List[Dict[str, Any]], 
                          llm_results: Optional[Dict[str, Any]], 
                          pdf_path: str) -> Dict[str, Any]:
        """결과 통합"""
        
        # 기본 결과 구조
        result = {
            'paper_info': {
                'file_path': pdf_path,
                'file_name': os.path.basename(pdf_path),
                'total_pages': len(pdf_data['pages']),
                'total_tables': len(pdf_data['tables']),
                'metadata': pdf_data.get('metadata', {})
            },
            'tables': structured_tables,
            'experiments': [],
            'processing_info': {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'pipeline_version': '1.0.0',
                'llm_used': llm_results is not None
            }
        }
        
        # LLM 결과 통합
        if llm_results and 'experiments' in llm_results:
            result['experiments'] = llm_results['experiments']
            result['processing_info']['llm_model'] = self.llm_processor.model_name if self.llm_processor else None
        
        # 스키마 검증
        try:
            validated_result = self._validate_final_schema(result)
            return validated_result
        except Exception as e:
            logger.warning(f"스키마 검증 실패: {e}")
            return result
    
    def _validate_final_schema(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """최종 결과 스키마 검증"""
        if PaperSchema is None:
            logger.warning("PaperSchema를 사용할 수 없습니다. 원본 데이터를 반환합니다.")
            return result
            
        try:
            # PaperSchema로 검증
            paper_schema = PaperSchema(**result)
            return paper_schema.model_dump()
        except Exception as e:
            logger.warning(f"스키마 검증 실패, 원본 데이터 반환: {e}")
            return result
    
    def _save_results(self, result: Dict[str, Any], pdf_path: str):
        """결과 저장"""
        try:
            # 파일명 생성
            pdf_name = Path(pdf_path).stem
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            
            # JSON 결과 저장
            json_path = self.output_dir / f"{pdf_name}_results_{timestamp}.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            # 요약 결과 저장
            summary_path = self.output_dir / f"{pdf_name}_summary_{timestamp}.json"
            summary = self._create_summary(result)
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            
            logger.info(f"결과 저장 완료: {json_path}")
            logger.info(f"요약 저장 완료: {summary_path}")
            
        except Exception as e:
            logger.error(f"결과 저장 중 오류: {e}")
            raise
    
    def _create_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """결과 요약 생성"""
        summary = {
            'paper_info': result['paper_info'],
            'statistics': {
                'total_tables': len(result['tables']),
                'total_experiments': len(result['experiments']),
                'total_metrics': sum(len(exp.get('metrics', [])) for exp in result['experiments']),
                'total_hyperparameters': sum(len(exp.get('hyperparameters', [])) for exp in result['experiments'])
            },
            'table_summary': [],
            'experiment_summary': []
        }
        
        # 표 요약
        for table in result['tables']:
            table_summary = {
                'table_id': table['table_id'],
                'page_number': table['page_number'],
                'rows': table['structure']['rows'],
                'columns': table['structure']['columns'],
                'metrics_count': len(table['metrics']),
                'hyperparameters_count': len(table['hyperparameters'])
            }
            summary['table_summary'].append(table_summary)
        
        # 실험 요약
        for exp in result['experiments']:
            exp_summary = {
                'experiment_id': exp['experiment_id'],
                'model_name': exp.get('model_name', 'Unknown'),
                'dataset': exp.get('dataset', 'Unknown'),
                'metrics_count': len(exp.get('metrics', [])),
                'hyperparameters_count': len(exp.get('hyperparameters', []))
            }
            summary['experiment_summary'].append(exp_summary)
        
        return summary
    
    def process_batch(self, pdf_paths: List[str], use_llm: bool = True) -> List[Dict[str, Any]]:
        """
        여러 PDF 파일 일괄 처리
        
        Args:
            pdf_paths: PDF 파일 경로 리스트
            use_llm: LLM 사용 여부
            
        Returns:
            처리 결과 리스트
        """
        results = []
        
        for i, pdf_path in enumerate(pdf_paths, 1):
            try:
                logger.info(f"배치 처리 진행: {i}/{len(pdf_paths)} - {pdf_path}")
                result = self.process_pdf(pdf_path, use_llm=use_llm)
                results.append(result)
                
            except Exception as e:
                logger.error(f"배치 처리 중 오류 ({pdf_path}): {e}")
                results.append({
                    'error': str(e),
                    'file_path': pdf_path,
                    'success': False
                })
        
        # 배치 결과 요약
        successful = sum(1 for r in results if r.get('success', True))
        logger.info(f"배치 처리 완료: {successful}/{len(pdf_paths)} 성공")
        
        return results
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """처리 통계 반환"""
        return {
            'output_directory': str(self.output_dir),
            'llm_initialized': self.llm_processor is not None,
            'llm_model': self.llm_processor.model_name if self.llm_processor else None,
            'config': self.config
        }

def main():
    """테스트용 메인 함수"""
    # 파이프라인 초기화
    config = {
        'output_dir': 'output',
        'pdf_parser': {},
        'table_extractor': {},
        'llm': {}
    }
    
    pipeline = PaperTableExtractionPipeline(config)
    
    # LLM 초기화 (선택사항)
    try:
        pipeline.initialize_llm("gpt2", use_quantization=False)
    except Exception as e:
        print(f"LLM 초기화 실패: {e}")
        print("LLM 없이 진행합니다.")
    
    # 테스트용 PDF 파일 처리
    test_pdf = "data/sample.pdf"
    
    if os.path.exists(test_pdf):
        try:
            result = pipeline.process_pdf(test_pdf, use_llm=True)
            print(f"처리 완료: {result['paper_info']['file_name']}")
            print(f"표 개수: {result['paper_info']['total_tables']}")
            print(f"실험 개수: {len(result['experiments'])}")
            
        except Exception as e:
            print(f"처리 중 오류: {e}")
    else:
        print(f"테스트 파일이 없습니다: {test_pdf}")
        print("샘플 PDF 파일을 data/ 디렉토리에 넣어주세요.")

if __name__ == "__main__":
    main()
