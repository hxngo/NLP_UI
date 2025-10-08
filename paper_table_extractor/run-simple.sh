#!/bin/bash

# 간단한 FastAPI + HTML UI 버전 실행 스크립트

set -e

echo "🚀 논문 표 추출기 간단 버전 시작..."

# Docker 이미지 빌드
echo "📦 Docker 이미지 빌드 중..."
docker build -f Dockerfile.simple -t paper-table-extractor-simple:latest .

# 기존 컨테이너 정리
echo "🧹 기존 컨테이너 정리 중..."
docker stop paper-extractor-simple 2>/dev/null || true
docker rm paper-extractor-simple 2>/dev/null || true

# 새 컨테이너 시작
echo "🌟 간단 버전 애플리케이션 시작 중..."
docker run -d \
    --name paper-extractor-simple \
    -p 8000:8000 \
    -v $(pwd)/output:/app/output \
    -v $(pwd)/datasets:/app/datasets \
    -e PYTHONPATH=/app \
    paper-table-extractor-simple:latest

# 헬스 체크
echo "⏳ 서비스 시작 대기 중..."
sleep 10

# 서비스 상태 확인
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ 서비스가 성공적으로 시작되었습니다!"
    echo ""
    echo "🌐 웹 애플리케이션: http://localhost:8000"
    echo "📚 API 문서: http://localhost:8000/docs"
    echo "🔍 헬스 체크: http://localhost:8000/health"
    echo ""
    echo "💡 사용법:"
    echo "   1. 웹 브라우저에서 http://localhost:8000 접속"
    echo "   2. PDF 파일을 드래그 앤 드롭으로 업로드"
    echo "   3. 처리 완료 후 결과 확인 및 다운로드"
    echo ""
    echo "🛑 종료하려면: docker stop paper-extractor-simple"
else
    echo "❌ 서비스 시작에 실패했습니다."
    echo "📋 로그 확인: docker logs paper-extractor-simple"
    exit 1
fi