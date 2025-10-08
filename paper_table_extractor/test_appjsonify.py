#!/usr/bin/env python3
"""
appjsonify 테스트 스크립트
"""

import sys
import os
from pathlib import Path

def test_appjsonify_import():
    """appjsonify 모듈 import 테스트"""
    try:
        import appjsonify
        print("✅ appjsonify import 성공!")
        print(f"   버전: {appjsonify.__version__ if hasattr(appjsonify, '__version__') else 'Unknown'}")
        return True
    except ImportError as e:
        print(f"❌ appjsonify import 실패: {e}")
        return False

def test_basic_functionality():
    """기본 기능 테스트"""
    try:
        from appjsonify.modules.doc import Document
        from appjsonify.modules.runner import BaseRunner
        
        print("✅ 기본 모듈 import 성공!")
        
        # 사용 가능한 모듈들 확인
        available_modules = BaseRunner.list_available()
        print(f"   사용 가능한 모듈 수: {len(available_modules)}")
        print(f"   주요 모듈들: {list(available_modules)[:10]}")
        
        return True
    except Exception as e:
        print(f"❌ 기본 기능 테스트 실패: {e}")
        return False

def test_pdf_processing():
    """PDF 처리 테스트 (샘플 PDF가 있을 경우)"""
    test_pdf_dir = Path("/raid/home/a202021038/workspace/projects/hong/paper_table_extractor/test_data")
    
    if not test_pdf_dir.exists():
        print("⚠️  테스트 PDF 디렉토리가 없습니다. 생성합니다...")
        test_pdf_dir.mkdir(parents=True, exist_ok=True)
        print("   테스트용 PDF 파일을 test_data/ 디렉토리에 넣어주세요.")
        return False
    
    pdf_files = list(test_pdf_dir.glob("*.pdf"))
    if not pdf_files:
        print("⚠️  테스트용 PDF 파일이 없습니다.")
        print("   test_data/ 디렉토리에 PDF 파일을 넣어주세요.")
        return False
    
    print(f"✅ {len(pdf_files)}개의 PDF 파일 발견!")
    for pdf_file in pdf_files:
        print(f"   - {pdf_file.name}")
    
    return True

def main():
    """메인 테스트 함수"""
    print("🚀 appjsonify 테스트 시작...\n")
    
    # 1. Import 테스트
    print("1. Import 테스트")
    if not test_appjsonify_import():
        return False
    print()
    
    # 2. 기본 기능 테스트
    print("2. 기본 기능 테스트")
    if not test_basic_functionality():
        return False
    print()
    
    # 3. PDF 처리 테스트
    print("3. PDF 처리 테스트")
    test_pdf_processing()
    print()
    
    print("🎉 기본 테스트 완료!")
    print("\n다음 단계:")
    print("1. test_data/ 디렉토리에 테스트용 PDF 파일 추가")
    print("2. appjsonify CLI로 실제 PDF 처리 테스트")
    print("3. 우리만의 모듈 개발 시작")
    
    return True

if __name__ == "__main__":
    main()