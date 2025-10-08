#!/usr/bin/env python3
"""
논문 표 추출 파이프라인 테스트
"""

import os
import sys
import json
import logging
from pathlib import Path

# 내부 모듈
sys.path.append(str(Path(__file__).parent))
from src.pipeline import PaperTableExtractionPipeline
from src.pdf_parser import PDFParser
from src.table_extraction import TableExtractor
from src.llm_integration import LLMTableProcessor

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_pdf_parser():
    """PDF 파서 테스트"""
    print("🔍 PDF 파서 테스트...")
    
    parser = PDFParser()
    
    # 테스트용 표 데이터 생성
    test_table = [
        ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
        ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
        ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%'],
        ['GPT-2', '82.1%', '81.5%', '82.7%', '82.1%']
    ]
    
    # 표 구조 추출 테스트
    structure = parser.extract_table_structure(test_table)
    print(f"✅ 표 구조 추출 성공: {structure['rows']}행 × {structure['columns']}열")
    
    return True

def test_table_extractor():
    """표 추출기 테스트"""
    print("🔍 표 추출기 테스트...")
    
    extractor = TableExtractor()
    
    # 테스트용 표 데이터
    test_table = [
        ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score', 'Learning Rate'],
        ['BERT', '85.2%', '84.1%', '86.3%', '85.2%', '0.001'],
        ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%', '0.0005'],
        ['GPT-2', '82.1%', '81.5%', '82.7%', '82.1%', '0.002']
    ]
    
    # 메트릭 추출 테스트
    metrics = extractor.extract_table_metrics(test_table)
    print(f"✅ 메트릭 추출 성공: {len(metrics)}개")
    for metric in metrics[:3]:  # 처음 3개만 출력
        print(f"   - {metric['name']}: {metric['value']} {metric['unit'] or ''}")
    
    # 하이퍼파라미터 추출 테스트
    hyperparams = extractor.extract_hyperparameters(test_table)
    print(f"✅ 하이퍼파라미터 추출 성공: {len(hyperparams)}개")
    for hyperparam in hyperparams:
        print(f"   - {hyperparam['name']}: {hyperparam['value']}")
    
    # 구조화된 형식 변환 테스트
    table_info = {'page_number': 1, 'table_index': 0}
    structured = extractor.convert_to_structured_format(test_table, table_info)
    print(f"✅ 구조화된 형식 변환 성공: {structured['table_id']}")
    
    return True

def test_llm_integration():
    """LLM 통합 테스트"""
    print("🔍 LLM 통합 테스트...")
    
    try:
        processor = LLMTableProcessor("gpt2")
        processor.load_model(use_quantization=False)  # CPU에서는 양자화 비활성화
        
        # 테스트용 표 데이터
        test_table = [
            ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
            ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
            ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%']
        ]
        
        table_info = {'page_number': 1, 'table_index': 0}
        
        # 표 처리 테스트
        result = processor.process_table(test_table, table_info)
        print(f"✅ LLM 표 처리 성공: {len(result.get('experiments', []))}개 실험")
        
        return True
        
    except Exception as e:
        print(f"❌ LLM 통합 테스트 실패: {e}")
        return False

def test_pipeline():
    """통합 파이프라인 테스트"""
    print("🔍 통합 파이프라인 테스트...")
    
    try:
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
            print("✅ LLM 초기화 성공")
        except Exception as e:
            print(f"⚠️ LLM 초기화 실패: {e}")
            print("LLM 없이 진행합니다.")
        
        # 처리 통계 확인
        stats = pipeline.get_processing_stats()
        print(f"✅ 파이프라인 통계: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ 통합 파이프라인 테스트 실패: {e}")
        return False

def test_schema_validation():
    """스키마 검증 테스트"""
    print("🔍 스키마 검증 테스트...")
    
    try:
        from src.schema import PaperSchema, Experiment, Metric, Hyperparameters
        
        # 테스트 데이터 생성
        test_data = {
            'paper_info': {
                'file_path': 'test.pdf',
                'file_name': 'test.pdf',
                'total_pages': 1,
                'total_tables': 1,
                'metadata': {}
            },
            'tables': [],
            'experiments': [
                {
                    'experiment_id': 'exp_1',
                    'model_name': 'BERT',
                    'dataset': 'GLUE',
                    'metrics': [
                        {
                            'name': 'accuracy',
                            'value': 85.2,
                            'unit': '%',
                            'provenance': {
                                'table_id': 'table_1',
                                'row_index': 1,
                                'column_index': 2
                            }
                        }
                    ],
                    'hyperparameters': [
                        {
                            'name': 'learning_rate',
                            'value': 0.001,
                            'provenance': {
                                'table_id': 'table_1',
                                'row_index': 1,
                                'column_index': 3
                            }
                        }
                    ]
                }
            ],
            'processing_info': {
                'timestamp': '2024-01-01 00:00:00',
                'pipeline_version': '1.0.0',
                'llm_used': True
            }
        }
        
        # 스키마 검증
        paper_schema = PaperSchema(**test_data)
        print("✅ 스키마 검증 성공")
        
        # JSON 직렬화 테스트
        json_str = paper_schema.to_json_string()
        print("✅ JSON 직렬화 성공")
        
        return True
        
    except Exception as e:
        print(f"❌ 스키마 검증 테스트 실패: {e}")
        return False

def create_sample_data():
    """샘플 데이터 생성"""
    print("🔍 샘플 데이터 생성...")
    
    # 출력 디렉토리 생성
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    # 샘플 표 데이터
    sample_tables = [
        {
            'table_id': 'table_1_0',
            'page_number': 1,
            'table_index': 0,
            'structure': {
                'rows': 4,
                'columns': 5,
                'headers': ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
                'data_rows': [
                    ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
                    ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%'],
                    ['GPT-2', '82.1%', '81.5%', '82.7%', '82.1%']
                ],
                'column_types': ['text', 'numeric', 'numeric', 'numeric', 'numeric']
            },
            'metrics': [
                {
                    'name': 'accuracy',
                    'value': 85.2,
                    'unit': '%',
                    'row_index': 1,
                    'column_index': 1,
                    'header': 'Accuracy',
                    'raw_value': '85.2%',
                    'confidence': 0.9
                }
            ],
            'hyperparameters': [],
            'validation': {
                'is_valid': True,
                'errors': [],
                'warnings': [],
                'suggestions': []
            },
            'raw_data': [
                ['Model', 'Accuracy', 'Precision', 'Recall', 'F1-Score'],
                ['BERT', '85.2%', '84.1%', '86.3%', '85.2%'],
                ['RoBERTa', '87.5%', '86.8%', '88.2%', '87.5%'],
                ['GPT-2', '82.1%', '81.5%', '82.7%', '82.1%']
            ]
        }
    ]
    
    # 샘플 실험 데이터
    sample_experiments = [
        {
            'experiment_id': 'exp_1',
            'model_name': 'BERT',
            'dataset': 'GLUE',
            'metrics': [
                {
                    'name': 'accuracy',
                    'value': 85.2,
                    'unit': '%',
                    'provenance': {
                        'table_id': 'table_1_0',
                        'row_index': 1,
                        'column_index': 1
                    }
                }
            ],
            'hyperparameters': []
        }
    ]
    
    # 샘플 결과 생성
    sample_result = {
        'paper_info': {
            'file_path': 'sample.pdf',
            'file_name': 'sample.pdf',
            'total_pages': 1,
            'total_tables': 1,
            'metadata': {}
        },
        'tables': sample_tables,
        'experiments': sample_experiments,
        'processing_info': {
            'timestamp': '2024-01-01 00:00:00',
            'pipeline_version': '1.0.0',
            'llm_used': True
        }
    }
    
    # JSON 파일로 저장
    sample_path = output_dir / "sample_results.json"
    with open(sample_path, 'w', encoding='utf-8') as f:
        json.dump(sample_result, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 샘플 데이터 생성 완료: {sample_path}")
    return True

def main():
    """메인 테스트 함수"""
    print("🚀 논문 표 추출 파이프라인 테스트 시작\n")
    
    tests = [
        ("PDF 파서", test_pdf_parser),
        ("표 추출기", test_table_extractor),
        ("LLM 통합", test_llm_integration),
        ("통합 파이프라인", test_pipeline),
        ("스키마 검증", test_schema_validation),
        ("샘플 데이터 생성", create_sample_data)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"테스트: {test_name}")
        print('='*50)
        
        try:
            success = test_func()
            results.append((test_name, success))
            
            if success:
                print(f"✅ {test_name} 테스트 성공")
            else:
                print(f"❌ {test_name} 테스트 실패")
                
        except Exception as e:
            print(f"❌ {test_name} 테스트 중 오류: {e}")
            results.append((test_name, False))
    
    # 결과 요약
    print(f"\n{'='*50}")
    print("테스트 결과 요약")
    print('='*50)
    
    successful = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ 성공" if success else "❌ 실패"
        print(f"{test_name}: {status}")
    
    print(f"\n총 {total}개 테스트 중 {successful}개 성공 ({successful/total*100:.1f}%)")
    
    if successful == total:
        print("🎉 모든 테스트가 성공했습니다!")
    else:
        print("⚠️ 일부 테스트가 실패했습니다. 로그를 확인해주세요.")

if __name__ == "__main__":
    main()
