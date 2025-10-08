#!/usr/bin/env python3
"""
Docker 환경에서 Qwen 모델 테스트
"""

import sys
import os
from pathlib import Path
import json
import time

def test_docker_environment():
    """Docker 환경 테스트"""
    print("🐳 Docker 환경 테스트...")
    
    # Docker 환경 확인
    if os.path.exists('/.dockerenv'):
        print("✅ Docker 컨테이너 내부에서 실행 중")
    else:
        print("⚠️  Docker 컨테이너 외부에서 실행 중")
    
    # Python 버전 확인
    print(f"✅ Python 버전: {sys.version}")
    
    # GPU 확인
    try:
        import torch
        print(f"✅ PyTorch 버전: {torch.__version__}")
        if torch.cuda.is_available():
            print(f"✅ CUDA 사용 가능: {torch.cuda.get_device_name(0)}")
            print(f"✅ GPU 메모리: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
        else:
            print("⚠️  CUDA를 사용할 수 없습니다")
    except ImportError:
        print("❌ PyTorch가 설치되지 않았습니다")
        return False
    
    return True

def test_qwen_import():
    """Qwen 모델 import 테스트"""
    print("\n🔍 Qwen 모델 import 테스트...")
    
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
        
        # 모델 로딩 (GPU 사용 가능하면 GPU로, 아니면 CPU로)
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"📱 디바이스: {device}")
        
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            device_map=device,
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
        
        # 디바이스로 이동
        import torch
        device = next(model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # 추론
        tokenizer.pad_token = tokenizer.eos_token
        with torch.no_grad():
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

def test_schema_integration():
    """스키마 통합 테스트"""
    print("\n🔍 스키마 통합 테스트...")
    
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

def main():
    """메인 테스트 함수"""
    print("🚀 Docker 환경에서 Qwen2.5-7B 모델 테스트 시작...\n")
    
    # 1. Docker 환경 테스트
    if not test_docker_environment():
        print("\n❌ Docker 환경 테스트 실패!")
        return False
    
    # 2. 기본 import 테스트
    if not test_qwen_import():
        print("\n❌ 기본 import 실패!")
        return False
    
    # 3. 스키마 테스트
    if not test_schema_integration():
        print("\n❌ 스키마 테스트 실패!")
        return False
    
    # 4. 모델 로딩 테스트
    print("\n⚠️  모델 로딩 테스트를 시작합니다...")
    tokenizer, model = test_qwen_model_loading()
    
    if tokenizer and model:
        # 5. 추론 테스트
        test_qwen_inference(tokenizer, model)
    
    print("\n🎉 Docker 환경에서 Qwen 모델 테스트 완료!")
    print("\n📋 다음 단계:")
    print("1. LoRA 파인튜닝 설정")
    print("2. 표 추출 파이프라인 구현")
    print("3. 웹 데모 UI 구현")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)