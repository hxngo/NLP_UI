# 논문 표 추출 프로젝트용 Dockerfile
FROM python:3.10-slim

# 시스템 패키지 업데이트 및 필요한 도구 설치
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    wget \
    curl \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgcc-s1 \
    && rm -rf /var/lib/apt/lists/*

# 작업 디렉토리 설정
WORKDIR /app

# Python 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 추가 ML 라이브러리 설치
RUN pip install --no-cache-dir \
    torch==2.0.1 \
    torchvision==0.15.2 \
    torchaudio==2.0.2 \
    transformers==4.30.0 \
    accelerate==0.20.0 \
    peft==0.4.0 \
    bitsandbytes==0.41.0

# 소스 코드 복사
COPY . .

# 포트 노출 (웹 데모용)
EXPOSE 8000

# 기본 명령어
CMD ["python", "demo/app.py"]