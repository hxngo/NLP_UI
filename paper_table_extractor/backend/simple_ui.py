#!/usr/bin/env python3
"""
DocParser - Extract Data from PDFs, Images & Documents
Advanced FastAPI backend with premium UI design
"""

import os
import sys
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List
import json
import time
import uuid
from datetime import datetime

# FastAPI 및 관련 라이브러리
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# 내부 모듈
sys.path.append(str(Path(__file__).parent.parent))
from src.pipeline import PaperTableExtractionPipeline

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI 앱 초기화
app = FastAPI(
    title="PaperTable AI",
    description="Advanced PDF Table Extraction Platform",
    version="2.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 전역 변수
pipeline = None
processing_tasks = {}

# Pydantic 모델
class ProcessingStatus(BaseModel):
    task_id: str
    status: str
    progress: int
    message: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class UploadResponse(BaseModel):
    task_id: str
    message: str
    status: str

# 시작 이벤트
@app.on_event("startup")
async def startup_event():
    global pipeline
    try:
        logger.info("논문 표 추출 파이프라인 초기화 중...")
        pipeline = PaperTableExtractionPipeline()
        logger.info("파이프라인 초기화 완료")
    except Exception as e:
        logger.error(f"파이프라인 초기화 실패: {e}")
        raise

# 메인 페이지
@app.get("/", response_class=HTMLResponse)
async def main_page():
    return """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DocParser - Extract Data from PDFs, Images & Documents</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {
            --primary: #6366f1;
            --primary-dark: #4f46e5;
            --secondary: #8b5cf6;
            --accent: #06b6d4;
            --success: #10b981;
            --warning: #f59e0b;
            --error: #ef4444;
            --gray-50: #f9fafb;
            --gray-100: #f3f4f6;
            --gray-200: #e5e7eb;
            --gray-300: #d1d5db;
            --gray-400: #9ca3af;
            --gray-500: #6b7280;
            --gray-600: #4b5563;
            --gray-700: #374151;
            --gray-800: #1f2937;
            --gray-900: #111827;
            --white: #ffffff;
            --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
            --shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
            --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
            --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
            --shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: var(--gray-800);
            line-height: 1.6;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
        }

        /* Header */
        .header {
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(20px);
            border-bottom: 1px solid var(--gray-200);
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .header-content {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 1rem 0;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary);
            text-decoration: none;
        }

        .logo i {
            font-size: 2rem;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .nav {
            display: flex;
            gap: 2rem;
        }

        .nav a {
            color: var(--gray-600);
            text-decoration: none;
            font-weight: 500;
            transition: color 0.2s;
        }

        .nav a:hover {
            color: var(--primary);
        }

        /* Main Content */
        .main {
            padding: 4rem 0;
        }

        .hero {
            text-align: center;
            margin-bottom: 4rem;
        }

        .hero h1 {
            font-size: 3.5rem;
            font-weight: 700;
            color: var(--white);
            margin-bottom: 1rem;
            text-shadow: 0 4px 8px rgba(0, 0, 0, 0.3);
        }

        .hero p {
            font-size: 1.25rem;
            color: rgba(255, 255, 255, 0.9);
            margin-bottom: 2rem;
            max-width: 600px;
            margin-left: auto;
            margin-right: auto;
        }

        .hero-badges {
            display: flex;
            justify-content: center;
            gap: 1rem;
            margin-bottom: 3rem;
        }

        .badge {
            background: rgba(255, 255, 255, 0.2);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.3);
            padding: 0.5rem 1rem;
            border-radius: 50px;
            color: var(--white);
            font-size: 0.875rem;
            font-weight: 500;
        }

        /* Upload Section */
        .upload-section {
            background: var(--white);
            border-radius: 24px;
            padding: 3rem;
            box-shadow: var(--shadow-xl);
            margin-bottom: 3rem;
        }

        .upload-header {
            text-align: center;
            margin-bottom: 2rem;
        }

        .upload-header h2 {
            font-size: 2rem;
            font-weight: 600;
            color: var(--gray-800);
            margin-bottom: 0.5rem;
        }

        .upload-header p {
            color: var(--gray-600);
            font-size: 1.125rem;
        }

        .upload-area {
            border: 2px dashed var(--gray-300);
            border-radius: 16px;
            padding: 3rem;
            text-align: center;
            transition: all 0.3s ease;
            cursor: pointer;
            position: relative;
            background: var(--gray-50);
        }

        .upload-area:hover {
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.05);
        }

        .upload-area.dragover {
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.1);
            transform: scale(1.02);
        }

        .upload-icon {
            font-size: 4rem;
            color: var(--primary);
            margin-bottom: 1rem;
        }

        .upload-text {
            font-size: 1.25rem;
            font-weight: 500;
            color: var(--gray-700);
            margin-bottom: 0.5rem;
        }

        .upload-subtext {
            color: var(--gray-500);
            margin-bottom: 1.5rem;
        }

        .upload-button {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: var(--white);
            border: none;
            padding: 0.875rem 2rem;
            border-radius: 12px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: var(--shadow-md);
        }

        .upload-button:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-lg);
        }

        .file-input {
            display: none;
        }

        /* Progress Section */
        .progress-section {
            background: var(--white);
            border-radius: 24px;
            padding: 3rem;
            box-shadow: var(--shadow-xl);
            margin-bottom: 3rem;
            display: none;
        }

        .progress-header {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 2rem;
        }

        .progress-icon {
            width: 3rem;
            height: 3rem;
            border-radius: 50%;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--white);
            font-size: 1.25rem;
        }

        .progress-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--gray-800);
        }

        .progress-bar {
            width: 100%;
            height: 8px;
            background: var(--gray-200);
            border-radius: 4px;
            overflow: hidden;
            margin-bottom: 1rem;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--primary), var(--secondary));
            border-radius: 4px;
            transition: width 0.3s ease;
            width: 0%;
        }

        .progress-text {
            color: var(--gray-600);
            font-size: 0.875rem;
        }

        /* Results Section */
        .results-section {
            background: var(--white);
            border-radius: 24px;
            padding: 3rem;
            box-shadow: var(--shadow-xl);
            display: none;
        }

        .results-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 2rem;
        }

        .results-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--gray-800);
        }

        .download-button {
            background: var(--success);
            color: var(--white);
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .download-button:hover {
            background: #059669;
            transform: translateY(-1px);
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            background: var(--gray-50);
            padding: 1.5rem;
            border-radius: 16px;
            text-align: center;
        }

        .stat-number {
            font-size: 2rem;
            font-weight: 700;
            color: var(--primary);
            margin-bottom: 0.5rem;
        }

        .stat-label {
            color: var(--gray-600);
            font-size: 0.875rem;
            font-weight: 500;
        }

        .tables-section {
            margin-top: 2rem;
        }

        .table-card {
            background: var(--gray-50);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
        }

        .table-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1rem;
        }

        .table-title {
            font-weight: 600;
            color: var(--gray-800);
        }

        .table-page {
            background: var(--primary);
            color: var(--white);
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 500;
        }

        .table-content {
            background: var(--white);
            border-radius: 12px;
            padding: 1rem;
            overflow-x: auto;
        }

        .data-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.875rem;
        }

        .data-table th,
        .data-table td {
            padding: 0.75rem;
            text-align: left;
            border-bottom: 1px solid var(--gray-200);
        }

        .data-table th {
            background: var(--gray-100);
            font-weight: 600;
            color: var(--gray-700);
        }

        .data-table tr:hover {
            background: var(--gray-50);
        }

        /* Error Section */
        .error-section {
            background: var(--white);
            border-radius: 24px;
            padding: 3rem;
            box-shadow: var(--shadow-xl);
            display: none;
            text-align: center;
        }

        .error-icon {
            font-size: 4rem;
            color: var(--error);
            margin-bottom: 1rem;
        }

        .error-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--gray-800);
            margin-bottom: 0.5rem;
        }

        .error-message {
            color: var(--gray-600);
            margin-bottom: 2rem;
        }

        .retry-button {
            background: var(--primary);
            color: var(--white);
            border: none;
            padding: 0.875rem 2rem;
            border-radius: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .retry-button:hover {
            background: var(--primary-dark);
            transform: translateY(-1px);
        }

        /* Loading Animation */
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: var(--white);
            animation: spin 1s ease-in-out infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        /* Responsive */
        @media (max-width: 768px) {
            .hero h1 {
                font-size: 2.5rem;
            }
            
            .upload-section,
            .progress-section,
            .results-section,
            .error-section {
                padding: 2rem;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }

        /* Hero CTA Styles */
        .hero-cta {
            display: flex;
            gap: 1rem;
            margin: 2rem 0;
            justify-content: center;
        }

        .cta-primary, .cta-secondary {
            padding: 1rem 2rem;
            border-radius: 8px;
            font-weight: 600;
            font-size: 1.1rem;
            cursor: pointer;
            transition: all 0.3s ease;
            border: none;
        }

        .cta-primary {
            background: var(--primary);
            color: white;
        }

        .cta-primary:hover {
            background: var(--primary-dark);
            transform: translateY(-2px);
        }

        .cta-secondary {
            background: transparent;
            color: var(--primary);
            border: 2px solid var(--primary);
        }

        .cta-secondary:hover {
            background: var(--primary);
            color: white;
        }

        /* Section Headers */
        .section-header {
            text-align: center;
            margin-bottom: 3rem;
        }

        .section-header h2 {
            font-size: 2.5rem;
            margin-bottom: 1rem;
            color: #1f2937;
            font-weight: 700;
        }

        .section-header p {
            font-size: 1.2rem;
            color: #4b5563;
            max-width: 600px;
            margin: 0 auto;
        }

        /* How it Works Section */
        .how-it-works {
            padding: 4rem 0;
            background: #f8fafc;
        }

        .steps-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 2rem;
            max-width: 1000px;
            margin: 0 auto;
        }

        .step {
            text-align: center;
            padding: 2rem;
            background: white;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        .step-icon {
            width: 80px;
            height: 80px;
            background: var(--primary);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1.5rem;
            color: white;
            font-size: 2rem;
        }

        .step h3 {
            font-size: 1.5rem;
            margin-bottom: 1rem;
            color: #1f2937;
            font-weight: 600;
        }

        .step p {
            color: #4b5563;
            line-height: 1.6;
        }

        /* Templates Section */
        .templates-section {
            padding: 4rem 0;
        }

        .templates-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            max-width: 1200px;
            margin: 0 auto;
        }

        .template-card {
            background: white;
            border: 1px solid var(--gray-200);
            border-radius: 12px;
            padding: 2rem;
            text-align: center;
            transition: all 0.3s ease;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }

        .template-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
        }

        .template-icon {
            width: 60px;
            height: 60px;
            background: var(--primary-light);
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem;
            color: var(--primary);
            font-size: 1.5rem;
        }

        .template-card h3 {
            font-size: 1.3rem;
            margin-bottom: 0.5rem;
            color: #1f2937;
            font-weight: 600;
        }

        .template-card p {
            color: #4b5563;
            font-size: 0.9rem;
            line-height: 1.5;
        }

        /* Integrations Section */
        .integrations-section {
            padding: 4rem 0;
            background: #f8fafc;
        }

        .integrations-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 3rem;
            max-width: 1000px;
            margin: 0 auto;
        }

        .integration-category h3 {
            font-size: 1.5rem;
            margin-bottom: 1.5rem;
            color: #1f2937;
            text-align: center;
            font-weight: 600;
        }

        .integration-icons {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1rem;
        }

        .integration-icon {
            background: white;
            border: 1px solid var(--gray-200);
            border-radius: 8px;
            padding: 1rem;
            text-align: center;
            transition: all 0.3s ease;
        }

        .integration-icon:hover {
            border-color: var(--primary);
            transform: translateY(-2px);
        }

        .integration-icon i {
            font-size: 1.5rem;
            color: var(--primary);
            margin-bottom: 0.5rem;
            display: block;
        }

        .integration-icon span {
            font-size: 0.9rem;
            color: #374151;
            font-weight: 500;
        }

        /* Testimonials Section */
        .testimonials-section {
            padding: 4rem 0;
        }

        .testimonials-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 2rem;
            max-width: 1000px;
            margin: 0 auto 3rem;
        }

        .testimonial {
            background: white;
            border: 1px solid var(--gray-200);
            border-radius: 12px;
            padding: 2rem;
        }

        .testimonial-content p {
            font-size: 1.1rem;
            color: #374151;
            font-style: italic;
            margin-bottom: 1.5rem;
            line-height: 1.6;
        }

        .testimonial-author {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .author-info h4 {
            margin: 0;
            color: #1f2937;
            font-weight: 600;
        }

        .author-info span {
            color: #6b7280;
            font-size: 0.9rem;
        }

        .testimonial-rating {
            color: #fbbf24;
        }

        .trust-badges {
            display: flex;
            justify-content: center;
            gap: 2rem;
            flex-wrap: wrap;
        }

        .trust-badge {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: #4b5563;
            font-weight: 500;
        }

        .trust-badge i {
            color: var(--primary);
        }

        /* Footer */
        .footer {
            background: var(--gray-900);
            color: white;
            padding: 3rem 0 1rem;
        }

        .footer-content {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 2rem;
            margin-bottom: 2rem;
        }

        .footer-section h3 {
            margin-bottom: 1rem;
            color: white;
        }

        .footer-section ul {
            list-style: none;
            padding: 0;
        }

        .footer-section li {
            margin-bottom: 0.5rem;
        }

        .footer-section a {
            color: var(--gray-400);
            text-decoration: none;
            transition: color 0.3s ease;
        }

        .footer-section a:hover {
            color: white;
        }

        .footer-bottom {
            border-top: 1px solid var(--gray-700);
            padding-top: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 1rem;
        }

        .footer-links {
            display: flex;
            gap: 1rem;
        }

        .footer-links a {
            color: var(--gray-400);
            text-decoration: none;
            font-size: 0.9rem;
        }

        .footer-links a:hover {
            color: white;
        }

        /* Navigation Styles */
        .nav-login {
            color: var(--gray-600) !important;
        }

        .nav-trial {
            background: var(--primary) !important;
            color: white !important;
            padding: 0.5rem 1rem !important;
            border-radius: 6px !important;
        }

        .nav-trial:hover {
            background: var(--primary-dark) !important;
        }

        /* Dark mode support */
        @media (prefers-color-scheme: dark) {
            :root {
                --gray-50: #1f2937;
                --gray-100: #374151;
                --gray-200: #4b5563;
                --gray-300: #6b7280;
                --gray-400: #9ca3af;
                --gray-500: #d1d5db;
                --gray-600: #e5e7eb;
                --gray-700: #f3f4f6;
                --gray-800: #f9fafb;
                --gray-900: #ffffff;
                --white: #111827;
            }
            
            .how-it-works {
                background: #1f2937 !important;
            }
            
            .integrations-section {
                background: #1f2937 !important;
            }
            
            .section-header h2 {
                color: #ffffff !important;
            }
            
            .section-header p {
                color: #d1d5db !important;
            }
            
            .step h3 {
                color: #ffffff !important;
            }
            
            .step p {
                color: #d1d5db !important;
            }
            
            .integration-category h3 {
                color: #ffffff !important;
            }
        }
    </style>
</head>
<body>
    <!-- Header -->
    <header class="header">
        <div class="container">
            <div class="header-content">
                <a href="/" class="logo">
                    <i class="fas fa-file-alt"></i>
                    DocParser
                </a>
                <nav class="nav">
                    <a href="#product">Product</a>
                    <a href="#solutions">Solutions</a>
                    <a href="#templates">Templates</a>
                    <a href="#pricing">Pricing</a>
                    <a href="#resources">Resources</a>
                    <a href="#login" class="nav-login">Log In</a>
                    <a href="#trial" class="nav-trial">Free Trial</a>
                </nav>
            </div>
        </div>
    </header>

    <!-- Main Content -->
    <main class="main">
        <div class="container">
            <!-- Hero Section -->
            <section class="hero">
                <h1>Extract Data from PDFs, Images & Documents</h1>
                <p>Transform unstructured documents into structured data with AI-powered precision. No coding required.</p>
                <div class="hero-cta">
                    <button class="cta-primary" onclick="scrollToUpload()">
                        <i class="fas fa-upload"></i> Start Free Trial
                    </button>
                    <button class="cta-secondary" onclick="scrollToPricing()">
                        View Plans
                    </button>
                </div>
                <div class="hero-badges">
                    <span class="badge"><i class="fas fa-check"></i> No Credit Card Required</span>
                    <span class="badge"><i class="fas fa-clock"></i> Setup in 2 Minutes</span>
                    <span class="badge"><i class="fas fa-shield-alt"></i> Enterprise Security</span>
                </div>
            </section>

            <!-- How it Works Section -->
            <section class="how-it-works">
                <div class="section-header">
                    <h2>How DocParser Works</h2>
                    <p>Extract data from any document in three simple steps</p>
                </div>
                <div class="steps-grid">
                    <div class="step">
                        <div class="step-icon">
                            <i class="fas fa-upload"></i>
                        </div>
                        <h3>1. Upload & Import</h3>
                        <p>Upload your PDFs, images, or documents. DocParser automatically detects and imports your files.</p>
                    </div>
                    <div class="step">
                        <div class="step-icon">
                            <i class="fas fa-cogs"></i>
                        </div>
                        <h3>2. Define Rules</h3>
                        <p>Use our visual rule builder to define what data to extract. No coding required.</p>
                    </div>
                    <div class="step">
                        <div class="step-icon">
                            <i class="fas fa-download"></i>
                        </div>
                        <h3>3. Export & Integrate</h3>
                        <p>Get structured data in Excel, CSV, JSON, or integrate directly with your favorite tools.</p>
                    </div>
                </div>
            </section>

            <!-- Upload Section -->
            <section class="upload-section" id="uploadSection">
                <div class="upload-header">
                    <h2>Upload Your PDF</h2>
                    <p>Drag and drop your academic paper or click to browse</p>
                </div>
                <div class="upload-area" id="uploadArea">
                    <div class="upload-icon">
                        <i class="fas fa-cloud-upload-alt"></i>
                    </div>
                    <div class="upload-text">Drop your PDF here</div>
                    <div class="upload-subtext">or click to select a file</div>
                    <button class="upload-button" onclick="document.getElementById('fileInput').click()">
                        <i class="fas fa-file-pdf"></i> Choose File
                    </button>
                    <input type="file" id="fileInput" class="file-input" accept=".pdf" />
                </div>
            </section>

            <!-- Templates Section -->
            <section class="templates-section">
                <div class="section-header">
                    <h2>Pre-built Templates</h2>
                    <p>Get started quickly with our ready-to-use document templates</p>
                </div>
                <div class="templates-grid">
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-file-invoice"></i>
                        </div>
                        <h3>Invoices</h3>
                        <p>Extract vendor, amount, date, and line items from invoices</p>
                    </div>
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-shopping-cart"></i>
                        </div>
                        <h3>Purchase Orders</h3>
                        <p>Parse PO numbers, suppliers, quantities, and pricing</p>
                    </div>
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-university"></i>
                        </div>
                        <h3>Bank Statements</h3>
                        <p>Extract transactions, balances, and account details</p>
                    </div>
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-handshake"></i>
                        </div>
                        <h3>Contracts</h3>
                        <p>Parse contract terms, parties, dates, and key clauses</p>
                    </div>
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-users"></i>
                        </div>
                        <h3>HR Documents</h3>
                        <p>Extract employee data, salaries, and benefits information</p>
                    </div>
                    <div class="template-card">
                        <div class="template-icon">
                            <i class="fas fa-shipping-fast"></i>
                        </div>
                        <h3>Shipping Labels</h3>
                        <p>Parse tracking numbers, addresses, and delivery details</p>
                    </div>
                </div>
            </section>

            <!-- Progress Section -->
            <section class="progress-section" id="progressSection">
                <div class="progress-header">
                    <div class="progress-icon">
                        <i class="fas fa-cog fa-spin"></i>
                    </div>
                    <div class="progress-title">Processing Your Document</div>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill"></div>
                </div>
                <div class="progress-text" id="progressText">Initializing...</div>
            </section>

            <!-- Results Section -->
            <section class="results-section" id="resultsSection">
                <div class="results-header">
                    <div class="results-title">Extraction Results</div>
                    <button class="download-button" id="downloadButton">
                        <i class="fas fa-download"></i> Download JSON
                    </button>
                </div>
                <div class="stats-grid" id="statsGrid">
                    <!-- Stats will be populated here -->
                </div>
                <div class="tables-section" id="tablesSection">
                    <!-- Tables will be populated here -->
                </div>
            </section>

            <!-- Integrations Section -->
            <section class="integrations-section">
                <div class="section-header">
                    <h2>Export to Your Favorite Tools</h2>
                    <p>Connect DocParser with 1000+ apps and services</p>
                </div>
                <div class="integrations-grid">
                    <div class="integration-category">
                        <h3>Export Formats</h3>
                        <div class="integration-icons">
                            <div class="integration-icon">
                                <i class="fas fa-file-excel"></i>
                                <span>Excel</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fas fa-file-csv"></i>
                                <span>CSV</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fas fa-code"></i>
                                <span>JSON</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fas fa-file-code"></i>
                                <span>XML</span>
                            </div>
                        </div>
                    </div>
                    <div class="integration-category">
                        <h3>Automation Platforms</h3>
                        <div class="integration-icons">
                            <div class="integration-icon">
                                <i class="fas fa-bolt"></i>
                                <span>Zapier</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fas fa-cogs"></i>
                                <span>Workato</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fab fa-microsoft"></i>
                                <span>Power Automate</span>
                            </div>
                            <div class="integration-icon">
                                <i class="fas fa-cloud"></i>
                                <span>API</span>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- Testimonials Section -->
            <section class="testimonials-section">
                <div class="section-header">
                    <h2>Trusted by 10,000+ Companies</h2>
                    <p>See what our customers say about DocParser</p>
                </div>
                <div class="testimonials-grid">
                    <div class="testimonial">
                        <div class="testimonial-content">
                            <p>"DocParser saved us 20 hours per week on invoice processing. The accuracy is incredible."</p>
                        </div>
                        <div class="testimonial-author">
                            <div class="author-info">
                                <h4>Sarah Johnson</h4>
                                <span>CFO, TechCorp</span>
                            </div>
                            <div class="testimonial-rating">
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                            </div>
                        </div>
                    </div>
                    <div class="testimonial">
                        <div class="testimonial-content">
                            <p>"The visual rule builder is so intuitive. We had our first extraction working in minutes."</p>
                        </div>
                        <div class="testimonial-author">
                            <div class="author-info">
                                <h4>Mike Chen</h4>
                                <span>Operations Manager, RetailPlus</span>
                            </div>
                            <div class="testimonial-rating">
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                                <i class="fas fa-star"></i>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="trust-badges">
                    <div class="trust-badge">
                        <i class="fas fa-shield-alt"></i>
                        <span>SOC 2 Compliant</span>
                    </div>
                    <div class="trust-badge">
                        <i class="fas fa-lock"></i>
                        <span>256-bit SSL</span>
                    </div>
                    <div class="trust-badge">
                        <i class="fas fa-check-circle"></i>
                        <span>99.9% Uptime</span>
                    </div>
                </div>
            </section>

            <!-- Error Section -->
            <section class="error-section" id="errorSection">
                <div class="error-icon">
                    <i class="fas fa-exclamation-triangle"></i>
                </div>
                <div class="error-title">Processing Failed</div>
                <div class="error-message" id="errorMessage">An error occurred while processing your document.</div>
                <button class="retry-button" onclick="resetUpload()">Try Again</button>
            </section>
        </div>
    </main>

    <!-- Footer -->
    <footer class="footer">
        <div class="container">
            <div class="footer-content">
                <div class="footer-section">
                    <h3>Product</h3>
                    <ul>
                        <li><a href="#features">Features</a></li>
                        <li><a href="#templates">Templates</a></li>
                        <li><a href="#integrations">Integrations</a></li>
                        <li><a href="#api">API</a></li>
                    </ul>
                </div>
                <div class="footer-section">
                    <h3>Solutions</h3>
                    <ul>
                        <li><a href="#invoices">Invoice Processing</a></li>
                        <li><a href="#banking">Bank Statements</a></li>
                        <li><a href="#contracts">Contract Analysis</a></li>
                        <li><a href="#hr">HR Documents</a></li>
                    </ul>
                </div>
                <div class="footer-section">
                    <h3>Resources</h3>
                    <ul>
                        <li><a href="#docs">Documentation</a></li>
                        <li><a href="#tutorials">Tutorials</a></li>
                        <li><a href="#blog">Blog</a></li>
                        <li><a href="#support">Support</a></li>
                    </ul>
                </div>
                <div class="footer-section">
                    <h3>Company</h3>
                    <ul>
                        <li><a href="#about">About</a></li>
                        <li><a href="#careers">Careers</a></li>
                        <li><a href="#contact">Contact</a></li>
                        <li><a href="#privacy">Privacy</a></li>
                    </ul>
                </div>
            </div>
            <div class="footer-bottom">
                <p>&copy; 2024 DocParser. All rights reserved.</p>
                <div class="footer-links">
                    <a href="#terms">Terms of Service</a>
                    <a href="#privacy">Privacy Policy</a>
                    <a href="#security">Security</a>
                </div>
            </div>
        </div>
    </footer>

    <script>
        let currentTaskId = null;
        let pollInterval = null;

        // Upload area functionality
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');
        const uploadSection = document.getElementById('uploadSection');
        const progressSection = document.getElementById('progressSection');
        const resultsSection = document.getElementById('resultsSection');
        const errorSection = document.getElementById('errorSection');

        // Drag and drop events
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFileUpload(files[0]);
            }
        });

        uploadArea.addEventListener('click', () => {
            fileInput.click();
        });

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileUpload(e.target.files[0]);
            }
        });

        async function handleFileUpload(file) {
            if (!file.type.includes('pdf')) {
                alert('Please select a PDF file.');
                return;
            }

            const formData = new FormData();
            formData.append('file', file);

            try {
                showProgress();
                
                const response = await fetch('/upload', {
                    method: 'POST',
                    body: formData
                });

                const result = await response.json();
                
                if (result.task_id) {
                    currentTaskId = result.task_id;
                    startPolling();
                } else {
                    throw new Error(result.detail || 'Upload failed');
                }
            } catch (error) {
                console.error('Upload error:', error);
                showError(error.message);
            }
        }

        function showProgress() {
            uploadSection.style.display = 'none';
            resultsSection.style.display = 'none';
            errorSection.style.display = 'none';
            progressSection.style.display = 'block';
        }

        function showResults(data) {
            uploadSection.style.display = 'none';
            progressSection.style.display = 'none';
            errorSection.style.display = 'none';
            resultsSection.style.display = 'block';

            // Update stats
            const statsGrid = document.getElementById('statsGrid');
            const tables = data.tables || [];
            const experiments = data.experiments || [];
            
            statsGrid.innerHTML = `
                <div class="stat-card">
                    <div class="stat-number">${tables.length}</div>
                    <div class="stat-label">Tables Found</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${experiments.length}</div>
                    <div class="stat-label">Experiments</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${data.total_metrics || 0}</div>
                    <div class="stat-label">Metrics</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${data.total_hyperparameters || 0}</div>
                    <div class="stat-label">Hyperparameters</div>
                </div>
            `;

            // Update tables
            const tablesSection = document.getElementById('tablesSection');
            tablesSection.innerHTML = tables.map((table, index) => `
                <div class="table-card">
                    <div class="table-header">
                        <div class="table-title">Table ${index + 1}</div>
                        <div class="table-page">Page ${table.page_number || 'N/A'}</div>
                    </div>
                    <div class="table-content">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    ${table.headers ? table.headers.map(header => `<th>${header}</th>`).join('') : ''}
                                </tr>
                            </thead>
                            <tbody>
                                ${table.rows ? table.rows.map(row => `
                                    <tr>
                                        ${row.map(cell => `<td>${cell}</td>`).join('')}
                                    </tr>
                                `).join('') : ''}
                            </tbody>
                        </table>
                    </div>
                </div>
            `).join('');

            // Update download button
            const downloadButton = document.getElementById('downloadButton');
            downloadButton.onclick = () => downloadResults(data);
        }

        function showError(message) {
            uploadSection.style.display = 'none';
            progressSection.style.display = 'none';
            resultsSection.style.display = 'none';
            errorSection.style.display = 'block';
            
            document.getElementById('errorMessage').textContent = message;
        }

        function resetUpload() {
            uploadSection.style.display = 'block';
            progressSection.style.display = 'none';
            resultsSection.style.display = 'none';
            errorSection.style.display = 'none';
            
            if (pollInterval) {
                clearInterval(pollInterval);
                pollInterval = null;
            }
            
            currentTaskId = null;
            fileInput.value = '';
        }

        // New CTA functions
        function scrollToUpload() {
            document.getElementById('uploadSection').scrollIntoView({ 
                behavior: 'smooth' 
            });
        }

        function scrollToPricing() {
            // For now, just scroll to templates section
            document.querySelector('.templates-section').scrollIntoView({ 
                behavior: 'smooth' 
            });
        }

        function startPolling() {
            if (pollInterval) {
                clearInterval(pollInterval);
            }
            
            pollInterval = setInterval(async () => {
                try {
                    const response = await fetch(`/status/${currentTaskId}`);
                    const status = await response.json();
                    
                    updateProgress(status);
                    
                    if (status.status === 'completed') {
                        clearInterval(pollInterval);
                        showResults(status.result);
                    } else if (status.status === 'failed') {
                        clearInterval(pollInterval);
                        showError(status.error || 'Processing failed');
                    }
                } catch (error) {
                    console.error('Polling error:', error);
                    clearInterval(pollInterval);
                    showError('Failed to check processing status');
                }
            }, 1000);
        }

        function updateProgress(status) {
            const progressFill = document.getElementById('progressFill');
            const progressText = document.getElementById('progressText');
            
            progressFill.style.width = `${status.progress}%`;
            progressText.textContent = status.message || 'Processing...';
        }

        function downloadResults(data) {
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `extraction_results_${new Date().toISOString().split('T')[0]}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }
    </script>
</body>
</html>
    """

# API 엔드포인트들
@app.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    task_id = str(uuid.uuid4())
    
    # 임시 파일로 저장
    temp_dir = Path("/app/temp")
    temp_dir.mkdir(exist_ok=True)
    
    temp_file = temp_dir / f"{task_id}_{file.filename}"
    
    try:
        with open(temp_file, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # 백그라운드에서 처리 시작
        asyncio.create_task(process_pdf_background(task_id, str(temp_file)))
        
        processing_tasks[task_id] = {
            "task_id": task_id,
            "status": "processing",
            "progress": 0,
            "message": "File uploaded successfully",
            "result": None,
            "error": None
        }
        
        return UploadResponse(
            task_id=task_id,
            message="File uploaded successfully",
            status="processing"
        )
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.get("/status/{task_id}", response_model=ProcessingStatus)
async def get_status(task_id: str):
    if task_id not in processing_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = processing_tasks[task_id]
    task["task_id"] = task_id  # task_id 추가
    return ProcessingStatus(**task)

async def process_pdf_background(task_id: str, file_path: str):
    try:
        global pipeline
        
        # 진행 상황 업데이트
        processing_tasks[task_id]["message"] = "Initializing pipeline..."
        processing_tasks[task_id]["progress"] = 10
        
        if not pipeline:
            pipeline = PaperTableExtractionPipeline()
        
        processing_tasks[task_id]["message"] = "Processing PDF..."
        processing_tasks[task_id]["progress"] = 30
        
        # PDF 처리
        result = pipeline.process_pdf(file_path, use_llm=True)
        
        processing_tasks[task_id]["message"] = "Finalizing results..."
        processing_tasks[task_id]["progress"] = 90
        
        # 결과 저장
        processing_tasks[task_id]["status"] = "completed"
        processing_tasks[task_id]["progress"] = 100
        processing_tasks[task_id]["message"] = "Processing completed successfully"
        processing_tasks[task_id]["result"] = result
        
        # 임시 파일 삭제
        try:
            os.remove(file_path)
        except:
            pass
            
    except Exception as e:
        logger.error(f"Processing error for task {task_id}: {e}")
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["error"] = str(e)
        processing_tasks[task_id]["message"] = "Processing failed"
        
        # 임시 파일 삭제
        try:
            os.remove(file_path)
        except:
            pass

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)