#!/usr/bin/env python3
"""
논문 표 추출 웹 데모 애플리케이션 (MVP)
"""

import os
import sys
import logging
from pathlib import Path
import json
import time
from typing import Dict, Any, Optional
import pandas as pd

# 웹 프레임워크
import streamlit as st
import gradio as gr

# 내부 모듈
sys.path.append(str(Path(__file__).parent.parent))
from src.pipeline import PaperTableExtractionPipeline

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebDemo:
    """웹 데모 클래스 (MVP)"""
    
    def __init__(self):
        """데모 초기화"""
        self.pipeline = None
        self.config = {
            'output_dir': 'output',
            'pdf_parser': {},
            'table_extractor': {},
            'llm': {}
        }
        
    def initialize_pipeline(self, model_name: str = "gpt2", use_llm: bool = True):
        """파이프라인 초기화"""
        try:
            self.pipeline = PaperTableExtractionPipeline(self.config)
            
            if use_llm:
                self.pipeline.initialize_llm(model_name, use_quantization=False)
                return True, f"파이프라인 초기화 완료 (모델: {model_name})"
            else:
                return True, "파이프라인 초기화 완료 (LLM 없음)"
                
        except Exception as e:
            return False, f"파이프라인 초기화 실패: {e}"
    
    def process_pdf_file(self, uploaded_file, use_llm: bool = True, progress_callback=None) -> Dict[str, Any]:
        """업로드된 PDF 파일 처리 (진행상황 콜백 포함)"""
        if not self.pipeline:
            return {"error": "파이프라인이 초기화되지 않았습니다."}
        
        try:
            if progress_callback:
                progress_callback("📁 파일 저장 중...")
            
            # 임시 파일 저장
            temp_path = f"temp_{int(time.time())}.pdf"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.read())
            
            if progress_callback:
                progress_callback("🔍 PDF 파싱 중...")
            
            # PDF 처리
            result = self.pipeline.process_pdf(temp_path, use_llm=use_llm)
            
            if progress_callback:
                progress_callback("✅ 처리 완료!")
            
            # 임시 파일 삭제
            os.remove(temp_path)
            
            return result
            
        except Exception as e:
            logger.error(f"PDF 처리 중 오류: {e}")
            return {"error": str(e)}

def streamlit_app():
    """Streamlit 웹 애플리케이션 (MVP)"""
    st.set_page_config(
        page_title="논문 표 추출기 MVP",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 논문 표 추출기 MVP")
    st.markdown("**학술 논문 PDF에서 표 데이터를 자동으로 추출하여 구조화된 JSON으로 변환합니다.**")
    
    # 간단한 설정 (사이드바 대신 메인 영역에)
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📁 PDF 파일 업로드")
        uploaded_file = st.file_uploader(
            "논문 PDF 파일을 선택하세요",
            type=['pdf'],
            help="학술 논문 PDF 파일을 업로드하면 표 데이터를 자동으로 추출합니다."
        )
    
    with col2:
        st.subheader("⚙️ 설정")
        model_name = st.selectbox(
            "LLM 모델",
            ["gpt2", "Qwen/Qwen2-0.5B-Instruct"],
            index=0,
            help="사용할 언어 모델을 선택하세요"
        )
        use_llm = st.checkbox("LLM 사용", value=True, help="LLM을 사용하여 구조화된 데이터 생성")
    
    # 파일이 업로드되면 자동으로 처리 시작
    if uploaded_file is not None:
        st.success(f"✅ 파일 업로드 완료: **{uploaded_file.name}**")
        
        # 파이프라인 초기화 및 처리
        if st.button("🚀 표 추출 시작", type="primary", use_container_width=True):
            # 진행상황 표시
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            def update_progress(message):
                status_text.text(message)
                progress_bar.progress(min(progress_bar.progress(0) + 0.3, 1.0))
            
            try:
                # 파이프라인 초기화
                status_text.text("🔧 파이프라인 초기화 중...")
                progress_bar.progress(0.1)
                
                demo = WebDemo()
                success, message = demo.initialize_pipeline(model_name, use_llm)
                
                if not success:
                    st.error(f"❌ {message}")
                    return
                
                progress_bar.progress(0.3)
                
                # PDF 처리
                result = demo.process_pdf_file(uploaded_file, use_llm=use_llm, progress_callback=update_progress)
                
                progress_bar.progress(1.0)
                status_text.text("✅ 처리 완료!")
                
                if "error" in result:
                    st.error(f"❌ 처리 중 오류 발생: {result['error']}")
                else:
                    st.success("🎉 처리 완료!")
                    display_results(result)
                    
            except Exception as e:
                st.error(f"❌ 예상치 못한 오류: {e}")
                logger.error(f"Unexpected error: {e}")
    
    # 샘플 파일로 테스트
    st.markdown("---")
    st.subheader("🧪 샘플 테스트")
    if st.button("기존 PDF로 테스트", help="이미 처리된 PDF 파일로 데모를 실행합니다"):
        sample_pdf_path = "datasets/raw/pavlik_studentmodels_2013.pdf"
        if os.path.exists(sample_pdf_path):
            with open(sample_pdf_path, "rb") as f:
                sample_file = type('MockFile', (), {'read': lambda: f.read(), 'name': 'pavlik_studentmodels_2013.pdf'})()
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                def update_progress(message):
                    status_text.text(message)
                    progress_bar.progress(min(progress_bar.progress(0) + 0.3, 1.0))
                
                try:
                    status_text.text("🔧 파이프라인 초기화 중...")
                    progress_bar.progress(0.1)
                    
                    demo = WebDemo()
                    success, message = demo.initialize_pipeline(model_name, use_llm)
                    
                    if success:
                        progress_bar.progress(0.3)
                        result = demo.process_pdf_file(sample_file, use_llm=use_llm, progress_callback=update_progress)
                        progress_bar.progress(1.0)
                        status_text.text("✅ 처리 완료!")
                        
                        if "error" not in result:
                            st.success("🎉 샘플 테스트 완료!")
                            display_results(result)
                        else:
                            st.error(f"❌ {result['error']}")
                    else:
                        st.error(f"❌ {message}")
                        
                except Exception as e:
                    st.error(f"❌ 샘플 테스트 오류: {e}")
        else:
            st.warning("⚠️ 샘플 PDF 파일을 찾을 수 없습니다.")

def display_results(result: Dict[str, Any]):
    """결과 표시 (개선된 MVP 버전)"""
    st.markdown("---")
    st.header("📋 처리 결과")
    
    # 기본 정보 (더 시각적으로)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📄 총 페이지", result['paper_info']['total_pages'])
    
    with col2:
        st.metric("📊 총 표 개수", result['paper_info']['total_tables'])
    
    with col3:
        st.metric("🧪 실험 개수", len(result['experiments']))
    
    with col4:
        total_metrics = sum(len(exp.get('metrics', [])) for exp in result['experiments'])
        st.metric("📈 총 메트릭", total_metrics)
    
    # 표 정보 (더 보기 좋게)
    if result['tables']:
        st.subheader("📊 추출된 표")
        
        for i, table in enumerate(result['tables']):
            with st.expander(f"📋 표 {i+1} (페이지 {table['page_number']}) - {table['structure']['rows']}행 × {table['structure']['columns']}열"):
                # 표 기본 정보
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**표 ID:** `{table['table_id']}`")
                    st.write(f"**메트릭 개수:** {len(table['metrics'])}")
                with col2:
                    st.write(f"**하이퍼파라미터 개수:** {len(table['hyperparameters'])}")
                
                # 표 데이터를 DataFrame으로 표시
                if table['raw_data']:
                    st.write("**📊 표 데이터:**")
                    try:
                        # raw_data가 리스트인 경우 DataFrame으로 변환
                        if isinstance(table['raw_data'], list) and len(table['raw_data']) > 0:
                            if isinstance(table['raw_data'][0], list):
                                # 2D 리스트인 경우
                                df = pd.DataFrame(table['raw_data'][1:], columns=table['raw_data'][0])
                            else:
                                # 딕셔너리 리스트인 경우
                                df = pd.DataFrame(table['raw_data'])
                        else:
                            df = pd.DataFrame(table['raw_data'])
                        
                        st.dataframe(df, use_container_width=True)
                    except Exception as e:
                        st.write("표 데이터를 표시할 수 없습니다:", str(e))
                        st.json(table['raw_data'])
                
                # 메트릭과 하이퍼파라미터를 탭으로 구분
                if table['metrics'] or table['hyperparameters']:
                    tab1, tab2 = st.tabs(["📈 메트릭", "⚙️ 하이퍼파라미터"])
                    
                    with tab1:
                        if table['metrics']:
                            for metric in table['metrics']:
                                st.write(f"• **{metric['name']}:** {metric['value']} {metric.get('unit', '')}")
                        else:
                            st.write("메트릭이 없습니다.")
                    
                    with tab2:
                        if table['hyperparameters']:
                            for hyperparam in table['hyperparameters']:
                                st.write(f"• **{hyperparam['name']}:** {hyperparam['value']}")
                        else:
                            st.write("하이퍼파라미터가 없습니다.")
    
    # 실험 정보 (간소화)
    if result['experiments']:
        st.subheader("🧪 실험 결과")
        
        for i, exp in enumerate(result['experiments']):
            with st.expander(f"🧪 실험 {i+1}: {exp.get('model_name', 'Unknown')}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**실험 ID:** `{exp['experiment_id']}`")
                    st.write(f"**모델:** {exp.get('model_name', 'Unknown')}")
                with col2:
                    st.write(f"**데이터셋:** {exp.get('dataset', 'Unknown')}")
                
                # 메트릭과 하이퍼파라미터를 탭으로 구분
                if exp.get('metrics') or exp.get('hyperparameters'):
                    tab1, tab2 = st.tabs(["📈 메트릭", "⚙️ 하이퍼파라미터"])
                    
                    with tab1:
                        if exp.get('metrics'):
                            for metric in exp['metrics']:
                                st.write(f"• **{metric['name']}:** {metric['value']} {metric.get('unit', '')}")
                        else:
                            st.write("메트릭이 없습니다.")
                    
                    with tab2:
                        if exp.get('hyperparameters'):
                            for hyperparam in exp['hyperparameters']:
                                st.write(f"• **{hyperparam['name']}:** {hyperparam['value']}")
                        else:
                            st.write("하이퍼파라미터가 없습니다.")
    
    # JSON 다운로드 (더 눈에 띄게)
    st.markdown("---")
    st.subheader("💾 결과 다운로드")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.write("추출된 모든 데이터를 JSON 형식으로 다운로드할 수 있습니다.")
    with col2:
        json_str = json.dumps(result, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 JSON 다운로드",
            data=json_str,
            file_name=f"extraction_results_{int(time.time())}.json",
            mime="application/json",
            use_container_width=True
        )

def gradio_app():
    """Gradio 웹 애플리케이션 (MVP)"""
    
    def process_pdf_gradio(file, model_name, use_llm):
        """Gradio용 PDF 처리 함수"""
        if file is None:
            return "파일을 업로드해주세요.", None
        
        try:
            # 파이프라인 초기화
            demo = WebDemo()
            success, message = demo.initialize_pipeline(model_name, use_llm)
            if not success:
                return f"❌ {message}", None
            
            # PDF 처리
            result = demo.process_pdf_file(file, use_llm=use_llm)
            
            if "error" in result:
                return f"❌ 처리 중 오류: {result['error']}", None
            
            # 결과 요약 (더 보기 좋게)
            summary = f"""✅ 처리 완료!

📄 파일: {result['paper_info']['file_name']}
📊 총 페이지: {result['paper_info']['total_pages']}
📋 총 표 개수: {result['paper_info']['total_tables']}
🧪 실험 개수: {len(result['experiments'])}
📈 총 메트릭: {sum(len(exp.get('metrics', [])) for exp in result['experiments'])}

💡 자세한 결과는 JSON 탭에서 확인하세요.
            """
            
            return summary, result
            
        except Exception as e:
            return f"❌ 오류 발생: {e}", None
    
    # Gradio 인터페이스 (간소화)
    with gr.Blocks(title="논문 표 추출기 MVP") as interface:
        gr.Markdown("# 📊 논문 표 추출기 MVP")
        gr.Markdown("**학술 논문 PDF에서 표 데이터를 자동으로 추출하여 구조화된 JSON으로 변환합니다.**")
        
        with gr.Row():
            with gr.Column(scale=1):
                file_input = gr.File(
                    label="📁 PDF 파일 업로드",
                    file_types=[".pdf"],
                    type="binary"
                )
                
                model_dropdown = gr.Dropdown(
                    choices=["gpt2", "Qwen/Qwen2-0.5B-Instruct"],
                    value="gpt2",
                    label="🤖 LLM 모델 선택"
                )
                
                use_llm_checkbox = gr.Checkbox(
                    value=True,
                    label="LLM 사용"
                )
                
                process_button = gr.Button("🚀 표 추출 시작", variant="primary", scale=1)
            
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("📋 결과 요약"):
                        output_text = gr.Textbox(
                            label="처리 결과",
                            lines=8,
                            interactive=False
                        )
                    
                    with gr.Tab("📄 JSON 결과"):
                        json_output = gr.JSON(
                            label="상세 JSON 결과",
                            interactive=False
                        )
        
        process_button.click(
            fn=process_pdf_gradio,
            inputs=[file_input, model_dropdown, use_llm_checkbox],
            outputs=[output_text, json_output]
        )
    
    return interface

def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(description="논문 표 추출 웹 데모")
    parser.add_argument("--framework", choices=["streamlit", "gradio"], default="streamlit",
                       help="웹 프레임워크 선택")
    parser.add_argument("--port", type=int, default=8000, help="포트 번호")
    parser.add_argument("--host", default="0.0.0.0", help="호스트 주소")
    
    args = parser.parse_args()
    
    if args.framework == "streamlit":
        streamlit_app()
    elif args.framework == "gradio":
        interface = gradio_app()
        interface.launch(server_name=args.host, server_port=args.port)

if __name__ == "__main__":
    main()
