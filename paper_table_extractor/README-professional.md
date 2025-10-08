# 논문 표 추출기 - 전문 버전

학술 논문 PDF에서 표 데이터를 자동으로 추출하여 구조화된 JSON으로 변환하는 전문적인 웹 애플리케이션입니다.

## ✨ 주요 특징

### 🎨 현대적인 UI/UX
- **React + Ant Design**: 전문적이고 반응형 웹 인터페이스
- **Framer Motion**: 부드러운 애니메이션과 전환 효과
- **Glassmorphism**: 현대적인 글래스모피즘 디자인
- **다크/라이트 테마**: 사용자 선호에 따른 테마 지원

### 🚀 고성능 백엔드
- **FastAPI**: 고성능 비동기 API 서버
- **실시간 처리**: WebSocket 기반 실시간 진행상황 추적
- **백그라운드 작업**: 비동기 PDF 처리로 사용자 경험 향상
- **RESTful API**: 표준화된 API 엔드포인트

### 📊 전문적인 데이터 시각화
- **인터랙티브 테이블**: 추출된 표 데이터의 동적 표시
- **JSON 뷰어**: 구조화된 데이터의 가독성 있는 표시
- **통계 대시보드**: 처리 결과의 시각적 요약
- **실시간 차트**: 처리 성능 및 통계 시각화

## 🏗️ 아키텍처

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Frontend │    │  FastAPI Backend │    │  PDF Processing │
│                 │    │                 │    │                 │
│ • Ant Design    │◄──►│ • RESTful API   │◄──►│ • pdfplumber    │
│ • Framer Motion │    │ • WebSocket     │    │ • PyMuPDF       │
│ • React Router  │    │ • Background    │    │ • LLM Integration│
│ • Axios         │    │   Tasks         │    │ • Table Extract │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 빠른 시작

### 1. 전문 버전 실행
```bash
# 실행 권한 부여
chmod +x run-professional.sh

# 전문 버전 시작
./run-professional.sh
```

### 2. 웹 애플리케이션 접속
- **메인 애플리케이션**: http://localhost:8000
- **API 문서**: http://localhost:8000/docs
- **헬스 체크**: http://localhost:8000/health

### 3. 사용법
1. **대시보드**: 전체 시스템 상태 및 최근 작업 확인
2. **파일 업로드**: PDF 파일을 드래그 앤 드롭으로 업로드
3. **실시간 모니터링**: 처리 진행상황을 실시간으로 확인
4. **결과 확인**: 추출된 표, 메트릭, 하이퍼파라미터 확인
5. **데이터 다운로드**: JSON 형식으로 결과 다운로드

## 🛠️ 개발 환경 설정

### 프론트엔드 개발
```bash
cd frontend
npm install
npm start
```

### 백엔드 개발
```bash
cd backend
pip install -r requirements.txt
python main.py
```

### 전체 개발 환경
```bash
# Docker Compose로 개발 환경 실행
docker-compose -f docker-compose.professional.yml up --build
```

## 📁 프로젝트 구조

```
paper_table_extractor/
├── frontend/                 # React 프론트엔드
│   ├── src/
│   │   ├── components/      # React 컴포넌트
│   │   ├── services/        # API 서비스
│   │   └── styles/          # CSS 스타일
│   ├── public/              # 정적 파일
│   └── package.json         # Node.js 의존성
├── backend/                 # FastAPI 백엔드
│   └── main.py             # 메인 서버 파일
├── src/                    # 핵심 처리 로직
│   ├── pipeline.py         # 메인 파이프라인
│   ├── pdf_parser.py       # PDF 파싱
│   ├── table_extraction.py # 표 추출
│   └── llm_integration.py  # LLM 통합
├── datasets/               # 데이터셋 관리
├── output/                 # 처리 결과
└── scripts/                # 유틸리티 스크립트
```

## 🔧 API 엔드포인트

### 파일 업로드
```http
POST /api/upload
Content-Type: multipart/form-data

{
  "file": "논문.pdf",
  "model_name": "gpt2",
  "use_llm": true
}
```

### 작업 상태 조회
```http
GET /api/status/{task_id}
```

### 처리 결과 조회
```http
GET /api/result/{task_id}
```

### 결과 다운로드
```http
GET /api/download/{task_id}
```

## 🎯 주요 기능

### 📊 대시보드
- 시스템 전체 상태 모니터링
- 최근 처리 작업 목록
- 성공률 및 통계 정보
- 빠른 시작 버튼

### 📁 파일 업로드
- 드래그 앤 드롭 인터페이스
- 실시간 파일 유효성 검사
- 처리 설정 (모델 선택, LLM 사용 여부)
- 진행상황 실시간 표시

### 📋 결과 표시
- 추출된 표의 인터랙티브 테이블
- 실험 결과 및 메트릭 시각화
- 하이퍼파라미터 정리된 표시
- 원본 JSON 데이터 뷰어

### 💾 데이터 관리
- JSON 형식 결과 다운로드
- 처리 기록 관리
- 작업 상태 추적
- 에러 로그 및 디버깅 정보

## 🔒 보안 및 성능

### 보안
- CORS 설정으로 안전한 API 접근
- 파일 업로드 유효성 검사
- 임시 파일 자동 정리
- 에러 정보 보안 처리

### 성능
- 비동기 처리로 응답성 향상
- 백그라운드 작업으로 사용자 경험 개선
- 실시간 상태 업데이트
- 효율적인 메모리 관리

## 🐳 Docker 배포

### 프로덕션 배포
```bash
# 이미지 빌드
docker build -f Dockerfile.professional -t paper-table-extractor:latest .

# 컨테이너 실행
docker run -d \
  --name paper-extractor \
  -p 8000:8000 \
  -v $(pwd)/output:/app/output \
  paper-table-extractor:latest
```

### Docker Compose
```bash
# 전체 스택 실행
docker-compose -f docker-compose.professional.yml up -d

# 로그 확인
docker-compose -f docker-compose.professional.yml logs -f

# 서비스 중지
docker-compose -f docker-compose.professional.yml down
```

## 📈 모니터링 및 로깅

### 헬스 체크
- `/health` 엔드포인트로 서비스 상태 확인
- Docker 헬스 체크 통합
- 자동 재시작 및 복구

### 로깅
- 구조화된 로그 출력
- 처리 단계별 상세 로그
- 에러 추적 및 디버깅 정보

## 🤝 기여하기

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다.

## 🆘 지원

문제가 발생하거나 질문이 있으시면:
- GitHub Issues를 통해 버그 리포트
- API 문서: http://localhost:8000/docs
- 헬스 체크: http://localhost:8000/health

---

**논문 표 추출기 전문 버전** - 학술 연구를 위한 강력한 도구 🚀