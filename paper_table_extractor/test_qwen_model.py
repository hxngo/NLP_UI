#!/usr/bin/env python3
"""
Qwen2.5-7B 모델 테스트 스크립트
"""

import sys
import os
from pathlib import Path
import json
import time

def test_qwen_import():
    """Qwen 모델 import 테스트"""
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        print("✅ transformers import 성공!")
        return True
    except ImportError as e:
        print(f"❌ transformers import 실패: {e}")
        return False

def test_qwen_model_loading():
    """Qwen 모델 로딩 테스트"""
    print("\n🔍 Qwen2.5-7B 모델 로딩 테스트...")
    
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        
        model_name = "Qwen/Qwen2.5-7B-Instruct"
        print(f"📥 모델 로딩 중: {model_name}")
        
        # 토크나이저 로딩
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        print("✅ 토크나이저 로딩 성공!")
        
        # 모델 로딩 (CPU로 먼저 테스트)
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype="auto",
            device_map="cpu",  # CPU로 먼저 테스트
            trust_remote_code=True
        )
        print("✅ 모델 로딩 성공!")
        
        return tokenizer, model
        
    except Exception as e:
        print(f"❌ 모델 로딩 실패: {e}")
        return None, None

def test_qwen_inference(tokenizer, model):
    """Qwen 모델 추론 테스트"""
    print("\n🔍 Qwen 모델 추론 테스트...")
    
    if tokenizer is None or model is None:
        print("❌ 모델이 로딩되지 않았습니다.")
        return False
    
    try:
        # 테스트 프롬프트
        prompt = """다음 표에서 실험 정보를 JSON 형태로 추출해주세요:

표:
| Model | Dataset | BLEU | Latency |
|-------|---------|------|---------|
| Transformer | WMT14 | 27.3 | 85.1ms |

JSON 형태로 답변해주세요:"""
        
        # 토크나이징
        inputs = tokenizer(prompt, return_tensors="pt")
        print("✅ 토크나이징 성공!")
        
        # 추론
        tokenizer.pad_token = tokenizer.eos_token
        outputs = model.generate(
            inputs.input_ids,
            max_new_tokens=200,
            temperature=0.7,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id
        )
        
        # 디코딩
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print("✅ 추론 성공!")
        print(f"📝 응답: {response}")
        
        return True
        
    except Exception as e:
        print(f"❌ 추론 실패: {e}")
        return False

def test_qwen_with_schema():
    """스키마와 함께 Qwen 테스트"""
    print("\n🔍 스키마와 함께 Qwen 테스트...")
    
    try:
        # 스키마 import
        sys.path.append(str(Path(__file__).parent / "src"))
        from schema import ExtractedTable, EXAMPLE_TABLE_DATA
        
        print("✅ 스키마 import 성공!")
        
        # 예시 데이터 검증
        table = ExtractedTable(**EXAMPLE_TABLE_DATA)
        print("✅ 스키마 검증 성공!")
        
        # JSON 직렬화
        json_data = table.model_dump_json(indent=2)
        print("✅ JSON 직렬화 성공!")
        
        return True
        
    except Exception as e:
        print(f"❌ 스키마 테스트 실패: {e}")
        return False

def test_memory_usage():
    """메모리 사용량 테스트"""
    print("\n🔍 메모리 사용량 테스트...")
    
    try:
        import psutil
        import torch
        
        # 현재 메모리 사용량
        process = psutil.Process()
        memory_info = process.memory_info()
        print(f"📊 현재 메모리 사용량: {memory_info.rss / 1024 / 1024:.2f} MB")
        
        # GPU 메모리 확인
        if torch.cuda.is_available():
            print(f"📊 GPU 메모리 사용량: {torch.cuda.memory_allocated() / 1024 / 1024:.2f} MB")
            print(f"📊 GPU 메모리 예약량: {torch.cuda.memory_reserved() / 1024 / 1024:.2f} MB")
        else:
            print("⚠️  GPU를 사용할 수 없습니다.")
        
        return True
        
    except Exception as e:
        print(f"❌ 메모리 테스트 실패: {e}")
        return False

def main():
    """메인 테스트 함수"""
    print("🚀 Qwen2.5-7B 모델 테스트 시작...\n")
    
    # 1. 기본 import 테스트
    if not test_qwen_import():
        print("\n❌ 기본 import 실패!")
        return False
    
    # 2. 메모리 사용량 테스트
    test_memory_usage()
    
    # 3. 스키마 테스트
    if not test_qwen_with_schema():
        print("\n❌ 스키마 테스트 실패!")
        return False
    
    # 4. 모델 로딩 테스트 (선택적)
    print("\n⚠️  모델 로딩 테스트는 시간이 오래 걸릴 수 있습니다.")
    print("   계속하시겠습니까? (y/n): ", end="")
    
    # 자동으로 계속 진행 (테스트 환경)
    print("y")
    
    tokenizer, model = test_qwen_model_loading()
    
    if tokenizer and model:
        # 5. 추론 테스트
        test_qwen_inference(tokenizer, model)
    
    print("\n🎉 Qwen 모델 테스트 완료!")
    print("\n📋 다음 단계:")
    print("1. LoRA 파인튜닝 설정")
    print("2. 표 추출 파이프라인 구현")
    print("3. 웹 데모 UI 구현")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)