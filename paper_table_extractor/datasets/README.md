# Datasets (Stage-1: Layout/Table Detection)

이 디렉토리는 1단계 데이터셋 준비(표/레이아웃 검출)에 필요한 공개 데이터셋을 관리합니다.
우선 DocBank, TableBank, PubLayNet을 권장합니다.

## 구성
- `config/sources.yaml`: 데이터셋 소스(URL, 대상 경로) 설정
- `raw/`: 원본 데이터(압축 전/후)
- `processed/`: 가공된 샘플 혹은 JSONL

## 설치 요구사항
- Python 3.10+
- `pip install pyyaml gdown`
- curl, unzip (OS 패키지)

## 다운로드
```bash
# TableBank/DocBank/PubLayNet 1단계 준비
python scripts/download_datasets.py

# 특정 데이터셋만
python scripts/download_datasets.py --only TableBank

# 일부 스킵
python scripts/download_datasets.py --skip_docbank --skip_publaynet
```

DocBank, PubLayNet은 용량이 매우 크고 포털/수동 다운로드가 필요할 수 있습니다.
다운로드 후 `datasets/raw/<DatasetName>` 하위에 압축을 풀어 배치하세요.

## 우리 스키마로의 매핑(개요)
`datasets/processed/*.jsonl`로 변환 시 다음 항목을 채웁니다.
- `id`: 고유 식별자 (dataset-origin + filename + index)
- `pdf_path` 또는 `image_path`: 원본 경로
- `page_number`: 페이지 번호(가능한 경우)
- `table_text`/`structure`: 원본 표/셀 구조 텍스트 또는 COCO 어노테이션 기반 구조
- `context`: 주변 문맥 텍스트(선택)
- `target_json`: 파인튜닝 목표 JSON (초기에는 빈 필드, 추후 라벨링/LLM 보강)

향후 `scripts/build_dataset.py`(이미 존재)와 연계해 JSONL을 생성하고,
필요 시 PubTabNet 등으로 구조 세밀화를 진행합니다.
