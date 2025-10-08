#!/bin/bash

# 논문 표 추출 프로젝트 Docker 빌드 스크립트

echo "🐳 논문 표 추출 프로젝트 Docker 빌드 시작..."

# 현재 디렉토리 확인
echo "📁 현재 디렉토리: $(pwd)"

# Docker 이미지 빌드
echo "🔨 Docker 이미지 빌드 중..."
docker build -t paper-table-extractor:latest .

if [ $? -eq 0 ]; then
    echo "✅ Docker 이미지 빌드 성공!"
else
    echo "❌ Docker 이미지 빌드 실패!"
    exit 1
fi

# Docker 컨테이너 실행 (개발 모드)
echo "🚀 Docker 컨테이너 실행 중..."
docker run -it --rm \
    --name paper_table_extractor_dev \
    --gpus all \
    -v $(pwd):/app \
    -v $(pwd)/data:/app/data \
    -v $(pwd)/models:/app/models \
    -v $(pwd)/output:/app/output \
    -p 8000:8000 \
    paper-table-extractor:latest \
    bash

echo "🎉 Docker 환경 설정 완료!"