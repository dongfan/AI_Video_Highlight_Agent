# streamlit_app.py

import streamlit as st
import os
import json
import tempfile # 임시 파일을 안전하게 처리하기 위해 사용
import shutil   # 임시 폴더 삭제를 위해 사용

# 기존 프로젝트 파일에서 필요한 함수와 클래스를 임포트
# (주의: 실제 main.py 파일에서 함수들을 임포트할 수 있도록 경로를 조정해야 합니다)
# 여기서는 편의상 main.py의 함수들을 직접 사용하는 것으로 가정합니다.
from main import (
    HighlightAgent, 
    generate_highlight_clips_pipeline, 
    generate_full_subtitled_video, 
    INPUT_VIDEO, # 설정값 임포트
    OUTPUT_AUDIO, 
    OUTPUT_CLIPS_DIR, 
    VIDEO_CONTEXT
)
from utils.ffmpeg_tools import extract_audio


# -----------------------------------------------------------
## 🌟 Streamlit 앱 인터페이스 정의
# -----------------------------------------------------------

def run_streamlit_app():
    st.set_page_config(page_title="AI 영상 하이라이트 & 자막 생성기", layout="wide")
    st.title("🎬 AI 비디오 에이전트")
    st.markdown("---")

    # 1. 모드 선택 사이드바
    st.sidebar.header("⚙️ 작업 모드 선택")
    mode = st.sidebar.radio(
        "수행할 작업을 선택하세요:",
        ('하이라이트 분석 및 클립 생성', '전체 영상 자막 통합'),
        index=0
    )

    # 2. 파일 업로드
    st.header("1. 영상 파일 업로드")
    uploaded_file = st.file_uploader(
        "MP4, MOV 등 영상 파일을 업로드하세요.", 
        type=['mp4', 'mov', 'avi']
    )

    # 3. 추가 옵션
    if mode == '하이라이트 분석 및 클립 생성':
        st.sidebar.header("🧠 하이라이트 분석 설정")
        context = st.sidebar.text_area(
            "영상 컨텍스트 (LLM에 전달):",
            value=VIDEO_CONTEXT,
            height=100
        )
    
    st.markdown("---")

    if uploaded_file is not None:
        st.video(uploaded_file, format='video/mp4')
        
        # 4. 실행 버튼
        if st.button(f"🚀 {mode} 시작"):
            # 임시 디렉토리 설정 및 파일 저장
            with tempfile.TemporaryDirectory() as temp_dir:
                
                # A. 임시 경로 정의
                temp_input_path = os.path.join(temp_dir, uploaded_file.name)
                temp_output_dir = os.path.join(temp_dir, "output")
                temp_audio_path = os.path.join(temp_dir, "audio.wav")
                os.makedirs(temp_output_dir, exist_ok=True)
                
                # B. 업로드된 파일 저장
                with open(temp_input_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                st.info(f"파일이 임시 경로에 저장되었습니다. 파이프라인 시작...")
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # --- 파이프라인 실행 ---
                try:
                    agent = HighlightAgent() # LLM, Whisper 초기화
                    
                    # 1. 오디오 추출
                    status_text.text("1/5: 오디오 추출 중...")
                    if not extract_audio(temp_input_path, temp_audio_path):
                        st.error("오디오 추출에 실패했습니다.")
                        return

                    # 2. STT 및 세그먼트 추출 (가장 오래 걸리는 작업)
                    status_text.text("2/5: Whisper STT 및 스크립트 추출 중... (시간 소요)")
                    transcript, all_segments = agent.get_transcript(temp_audio_path)
                    if not transcript:
                        st.error("스크립트 추출(STT)에 실패했습니다.")
                        return
                    progress_bar.progress(40)

                    # 3. 모드별 실행
                    if mode == '하이라이트 분석 및 클립 생성':
                        status_text.text("3/5: 하이라이트 분석 및 클립 생성 중...")
                        # a. 오디오 볼륨 분석
                        audio_peaks = analyze_audio_volume(temp_audio_path)
                        # b. LLM 분석
                        highlights_json = agent.analyze_highlights(
                            transcript, audio_peaks, context
                        )
                        progress_bar.progress(70)
                        
                        # c. 클립 생성
                        status_text.text("4/5: 클립 추출 및 자막 통합 중...")
                        generate_highlight_clips_pipeline(
                            temp_input_path, highlights_json, temp_output_dir, all_segments
                        )
                        
                    elif mode == '전체 영상 자막 통합':
                        status_text.text("3/5: 전체 영상 자막 통합 중...")
                        generate_full_subtitled_video(
                            temp_input_path, all_segments, temp_output_dir
                        )
                        progress_bar.progress(70)

                    # 5. 결과 표시
                    status_text.text("5/5: 결과 정리 및 표시...")
                    st.success("🎉 작업 완료! 생성된 파일을 다운로드하세요.")
                    
                    # 생성된 파일 목록 표시 및 다운로드 버튼 제공
                    output_files = os.listdir(temp_output_dir)
                    for file_name in output_files:
                        file_path = os.path.join(temp_output_dir, file_name)
                        if file_name.endswith(('.mp4', '.mov')):
                            with open(file_path, "rb") as file:
                                st.download_button(
                                    label=f"⬇️ 다운로드: {file_name}",
                                    data=file,
                                    file_name=file_name,
                                    mime='video/mp4'
                                )
                    progress_bar.progress(100)
                    
                except Exception as e:
                    st.error(f"파이프라인 실행 중 오류 발생: {e}")
                    st.exception(e)

if __name__ == '__main__':
    # 🚨 중요: main.py에서 필요한 함수들을 임포트할 수 있도록
    # PYTHONPATH 환경 변수 설정을 확인하거나, 해당 파일 경로에서 실행해야 합니다.
    run_streamlit_app()