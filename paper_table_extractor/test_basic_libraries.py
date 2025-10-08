#!/usr/bin/env python3
"""
기본 라이브러리 테스트 스크립트
"""

import sys
import os
from pathlib import Path

def test_basic_imports():
    """기본 라이브러리 import 테스트"""
    try:
        import pdfplumber
        print("✅ pdfplumber import 성공!")
    except ImportError as e:
        print(f"❌ pdfplumber import 실패: {e}")
        return False
    
    try:
        import camelot
        print("✅ camelot import 성공!")
    except ImportError as e:
        print(f"❌ camelot import 실패: {e}")
        return False
    
    try:
        import tabula
        print("✅ tabula import 성공!")
    except ImportError as e:
        print(f"❌ tabula import 실패: {e}")
        return False
    
    try:
        import pandas as pd
        print("✅ pandas import 성공!")
    except ImportError as e:
        print(f"❌ pandas import 실패: {e}")
        return False
    
    try:
        import numpy as np
        print("✅ numpy import 성공!")
    except ImportError as e:
        print(f"❌ numpy import 실패: {e}")
        return False
    
    try:
        import cv2
        print("✅ opencv import 성공!")
    except ImportError as e:
        print(f"❌ opencv import 실패: {e}")
        return False
    
    return True

def test_pdf_processing():
    """PDF 처리 기본 테스트"""
    print("\n🔍 PDF 처리 테스트...")
    
    # 테스트용 PDF 파일이 있는지 확인
    test_pdf_path = "/raid/home/a202021038/workspace/projects/hong/paper_table_extractor/test_data/sample.pdf"
    
    if not os.path.exists(test_pdf_path):
        print(f"⚠️  테스트 PDF 파일이 없습니다: {test_pdf_path}")
        print("   테스트용 PDF 파일을 준비해주세요.")
        return False
    
    try:
        import pdfplumber
        
        with pdfplumber.open(test_pdf_path) as pdf:
            print(f"✅ PDF 로딩 성공! 페이지 수: {len(pdf.pages)}")
            
            # 첫 번째 페이지에서 텍스트 추출 테스트
            first_page = pdf.pages[0]
            text = first_page.extract_text()
            print(f"✅ 텍스트 추출 성공! 텍스트 길이: {len(text) if text else 0}")
            
            # 표 추출 테스트
            tables = first_page.extract_tables()
            print(f"✅ 표 추출 성공! 표 개수: {len(tables) if tables else 0}")
            
    except Exception as e:
        print(f"❌ PDF 처리 실패: {e}")
        return False
    
    return True

def test_table_extraction():
    """표 추출 라이브러리 테스트"""
    print("\n🔍 표 추출 라이브러리 테스트...")
    
    try:
        import camelot
        
        # camelot 버전 확인
        print(f"✅ camelot 버전: {camelot.__version__}")
        
        # 사용 가능한 방법들 확인
        print("✅ camelot 사용 가능한 방법들:")
        print("   - camelot.read_pdf()")
        print("   - camelot.read_pdf_with_template()")
        
    except Exception as e:
        print(f"❌ camelot 테스트 실패: {e}")
        return False
    
    try:
        import tabula
        
        # tabula 버전 확인
        print(f"✅ tabula 버전: {tabula.__version__}")
        
    except Exception as e:
        print(f"❌ tabula 테스트 실패: {e}")
        return False
    
    return True

def main():
    """메인 테스트 함수"""
    print("🚀 기본 라이브러리 테스트 시작...\n")
    
    # 1. 기본 import 테스트
    if not test_basic_imports():
        print("\n❌ 기본 라이브러리 import 실패!")
        return False
    
    # 2. 표 추출 라이브러리 테스트
    if not test_table_extraction():
        print("\n❌ 표 추출 라이브러리 테스트 실패!")
        return False
    
    # 3. PDF 처리 테스트 (PDF 파일이 있는 경우에만)
    test_pdf_processing()
    
    print("\n🎉 모든 기본 테스트 완료!")
    print("\n📋 다음 단계:")
    print("1. 테스트용 PDF 파일 준비")
    print("2. Qwen2.5-7B 모델 설치")
    print("3. 표 추출 파이프라인 구현")
    print("4. JSON 스키마 정의")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)