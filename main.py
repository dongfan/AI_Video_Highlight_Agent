# main.py

import os
import json
import itertools # for flattening segment list
from utils.ffmpeg_tools import extract_audio, extract_video_clip, integrate_subtitles # 자막 통합 importfrom utils.audio_analysis import analyze_audio_volume # 오디오 분석
from utils.audio_analysis import analyze_audio_volume
from utils.srt_tools import create_srt_content # SRT 도구 import
from agent.ai_processor import HighlightAgent # AI 에이전트 클래스

# --- 설정 ---
INPUT_VIDEO = 'input/Trailer.mp4' 
OUTPUT_DIR = 'temp_data'
OUTPUT_AUDIO = os.path.join(OUTPUT_DIR, 'Trailer.wav')
OUTPUT_CLIPS_DIR = 'output'
VIDEO_CONTEXT = "1인칭 슈팅 게임(FPS) 플레이 영상. 폭발음이나 총성이 큰 하이라이트입니다."
# ---

def generate_highlight_clips_pipeline(input_video_path, highlights_json, output_dir, all_segments):
    """하이라이트 JSON을 사용하여 클립 추출 및 자막을 통합합니다."""
    
    print("\n--- 하이라이트 클립 자동 생성 시작 ---")
    os.makedirs(output_dir, exist_ok=True)
    success_count = 0
    
    for i, item in enumerate(highlights_json):
        title = item.get('highlight_title', f"clip_{i+1}")
        
        # 파일 이름으로 사용할 수 없는 특수 문자 제거 및 공백을 언더바('_')로 변경
        title_safe = "".join([c for c in title if c.isalnum() or c in (' ', '_', '-')]).strip()
        title_safe = title_safe.replace(' ', '_').replace('-', '_')[:30] # 최대 30자
        
        start = item.get('start_sec')
        end = item.get('end_sec')

        # 필수 필드 검증
        if start is None or end is None:
            print(f"⚠️ 경고: 클립 {i+1}의 시작/종료 시간(start_sec/end_sec)이 누락되어 건너뜁니다.")
            continue

        # 1. 클립 추출 경로 설정
        output_clip_no_subtitle = os.path.join(output_dir, f"temp_highlight_{i+1}.mp4")
        output_clip_final = os.path.join(output_dir, f"highlight_{i+1}_{title_safe}_sub.mp4")
        srt_path = os.path.join(output_dir, f"highlight_{i+1}_{title_safe}.srt")

        # 2. 클립 추출 (임시 파일로 저장)
        if not extract_video_clip(input_video_path, output_clip_no_subtitle, start, end):
            continue
            
        # 3. 클립 범위 내의 세그먼트만 필터링
        # clip_segments = [
        #     s for s in all_segments 
        #     if s['timestamp'] and s['timestamp'][0] >= start and s['timestamp'][1] <= end
        # ]
        clip_segments = []
        for s in all_segments:
            # s['timestamp']가 None이거나, 리스트가 아닐 경우 건너뜁니다.
            if s.get('timestamp') is None or not isinstance(s['timestamp'], list) or len(s['timestamp']) < 2:
                continue

            # 시작/종료 시간이 None인지 확인 (Whisper 문제 해결)
            segment_start = s['timestamp'][0]
            segment_end = s['timestamp'][1]
            
            if segment_start is None or segment_end is None:
                continue # 타임스탬프 중 하나라도 None이면 건너뜁니다.
            
            # 클립 범위 내에 있는지 확인
            if segment_start >= start and segment_end <= end:
                clip_segments.append(s)
                
        if clip_segments:
            # 4. SRT 파일 생성
            srt_content = create_srt_content(clip_segments, start)
            with open(srt_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            
            # 5. 자막 통합 (Burn-in)
            if integrate_subtitles(output_clip_no_subtitle, srt_path, output_clip_final):
                success_count += 1
                # 6. 임시 파일 정리
                os.remove(output_clip_no_subtitle)
                os.remove(srt_path)
        else:
            print(f"⚠️ 경고: 클립 {i+1}에 해당하는 대사 세그먼트가 없습니다. 자막 없이 클립을 유지합니다.")
            os.rename(output_clip_no_subtitle, output_clip_final) # 이름만 최종 파일로 변경
            success_count += 1
            
    print(f"🎉 총 {len(highlights_json)}개 중 {success_count}개의 클립 생성 완료.")
    return success_count

def run_agent_pipeline():
    if not os.path.exists(INPUT_VIDEO):
        print(f"⚠️ 경고: 입력 파일 {INPUT_VIDEO}을(를) 찾을 수 없습니다. 경로를 확인해주세요.")
        return

    # 1. AI 에이전트 초기화 (LLM 및 STT 로드)
    agent = HighlightAgent()
    
    # 2. 오디오 추출 (FFmpeg Tools)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if os.path.exists(OUTPUT_AUDIO):
        print(f"✅ 오디오 파일이 이미 존재합니다: {OUTPUT_AUDIO}. 추출을 건너뜁니다.")
    else:
        if not extract_audio(INPUT_VIDEO, OUTPUT_AUDIO):
            return

    # 3. 오디오 볼륨 피크 분석 (Audio Analysis)
    audio_peaks = analyze_audio_volume(OUTPUT_AUDIO)
    
    # 4. 스크립트 추출 (AI Processor)
    transcript, all_segments = agent.get_transcript(OUTPUT_AUDIO) 
    if not transcript or not all_segments:
        return
        
    # 5. 하이라이트 분석 (AI Processor - 멀티모달 데이터 통합)
    highlights_json = agent.analyze_highlights(
        transcript, 
        highlight_data=audio_peaks, 
        video_context=VIDEO_CONTEXT
    )
    
    if highlights_json:
        print("\n=== ✨ 분석된 하이라이트 구간 (JSON) ===")
        print(json.dumps(highlights_json, indent=4, ensure_ascii=False))
        
        # 6. 하이라이트 클립 생성 (통합 함수)
        generate_highlight_clips_pipeline(INPUT_VIDEO, highlights_json, OUTPUT_CLIPS_DIR, all_segments)
        
    else:
        print("\n분석 실패. 클립 생성을 건너뜁니다.")


if __name__ == "__main__":
    run_agent_pipeline()