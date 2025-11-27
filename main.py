# main.py

import os
import json
import argparse
import itertools # not strictly needed, but kept for consistency
# from utils.ffmpeg_tools import extract_audio, extract_video_clip, integrate_subtitles # 분리되어 개별 임포트 필요
from utils.ffmpeg_tools import extract_audio, extract_video_clip, integrate_subtitles
from utils.audio_analysis import analyze_audio_volume
from utils.srt_tools import create_srt_content
from agent.ai_processor import HighlightAgent

# --- 설정 ---
INPUT_VIDEO = 'input/Trailer.mp4' 
OUTPUT_DIR = 'temp_data'
OUTPUT_AUDIO = os.path.join(OUTPUT_DIR, 'Trailer.wav')
OUTPUT_CLIPS_DIR = 'output'
VIDEO_CONTEXT = "잔잔한 감성 애니메이션. 자연 풍경과 서정적인 배경음악이 강조된 장면입니다."
# ---

# -----------------------------------------------------------
## 🌟 공통 유틸리티: 클립 생성 및 자막 통합
# -----------------------------------------------------------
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
            
        # 3. 클립 범위 내의 세그먼트만 필터링 (Overlap Check 포함)
        clip_segments = []
        for s in all_segments:
            # None 또는 잘못된 형식의 타임스탬프 건너뛰기
            if s.get('timestamp') is None or not isinstance(s['timestamp'], list) or len(s['timestamp']) < 2:
                continue

            segment_start = s['timestamp'][0]
            segment_end = s['timestamp'][1]
            
            if segment_start is None or segment_end is None:
                continue
            
            # 세그먼트가 클립과 겹치는지 확인 (S_end > C_start AND S_start < C_end)
            if segment_end > start and segment_start < end:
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
                # os.remove(srt_path)
        else:
            print(f"⚠️ 경고: 클립 {i+1}에 해당하는 대사 세그먼트가 없습니다. 자막 없이 클립을 유지합니다.")
            os.rename(output_clip_no_subtitle, output_clip_final) # 이름만 최종 파일로 변경
            success_count += 1
            
    print(f"🎉 총 {len(highlights_json)}개 중 {success_count}개의 클립 생성 완료.")
    return success_count


# -----------------------------------------------------------
## 🌟 누락된 함수 구현: 전체 영상 자막 생성
# -----------------------------------------------------------
def generate_full_subtitled_video(input_video_path, all_segments, output_dir):
    """원본 영상 전체에 자막을 통합하여 새로운 파일을 생성합니다."""
    print("\n--- 전체 영상 자막 통합 시작 ---")
    
    # 1. SRT 파일 경로 및 최종 영상 경로 설정
    full_srt_path = os.path.join(output_dir, "full_video_transcript.srt")
    full_output_path = os.path.join(output_dir, "full_video_subtitled.mp4")
    
    # 2. SRT 파일 내용 생성 (클립 시작 시간은 0으로 설정하여 전체 영상 기준)
    srt_content = create_srt_content(all_segments, 0) 
    
    # 3. SRT 파일 저장
    try:
        os.makedirs(output_dir, exist_ok=True)
        with open(full_srt_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
    except Exception as e:
        print(f"❌ SRT 파일 쓰기 오류: {e}")
        return False
        
    # 4. 자막 통합 (Burn-in)
    if integrate_subtitles(input_video_path, full_srt_path, full_output_path):
        print(f"✅ 전체 영상 자막 통합 완료: {full_output_path}")
        # 임시 SRT 파일 정리
        os.remove(full_srt_path)
        return True
    
    return False

# -----------------------------------------------------------
## 🌟 1. 하이라이트 생성 및 클립 추출 파이프라인
# -----------------------------------------------------------
def run_highlight_pipeline(agent, INPUT_VIDEO, OUTPUT_AUDIO, OUTPUT_CLIPS_DIR, VIDEO_CONTEXT):
    """하이라이트 분석 및 개별 클립 생성 파이프라인."""
    
    # 오디오 볼륨 분석
    audio_peaks = analyze_audio_volume(OUTPUT_AUDIO)
    
    # STT 및 세그먼트 추출
    transcript, all_segments = agent.get_transcript(OUTPUT_AUDIO) 
    if not transcript or not all_segments:
        return
        
    # 하이라이트 분석 (Gemini API)
    highlights_json = agent.analyze_highlights(
        transcript, 
        highlight_data=audio_peaks, 
        video_context=VIDEO_CONTEXT
    )
    
    if highlights_json:
        print("\n=== ✨ 분석된 하이라이트 구간 (JSON) ===")
        print(json.dumps(highlights_json, indent=4, ensure_ascii=False))
        
        # 하이라이트 클립 생성 및 자막 통합
        generate_highlight_clips_pipeline(INPUT_VIDEO, highlights_json, OUTPUT_CLIPS_DIR, all_segments)
        
    else:
        print("\n분석 실패. 클립 생성을 건너뜁니다.")

# -----------------------------------------------------------
## 🌟 2. 전체 영상 자막 생성 파이프라인  
# -----------------------------------------------------------
def run_full_subtitle_pipeline(agent, INPUT_VIDEO, OUTPUT_AUDIO, OUTPUT_CLIPS_DIR):
    """전체 영상 자막 생성 파이프라인."""
    
    # 오디오 피크 분석은 필요 없으므로 생략합니다.
    
    # STT 및 세그먼트 추출
    _, all_segments = agent.get_transcript(OUTPUT_AUDIO)

    if not all_segments:
        return
        
    # 🌟🌟🌟 1. LLM 호출: 스크립트 정제 (NEW STEP) 🌟🌟🌟
    if all_segments:
        print("\n🧠 LLM을 사용하여 자막 텍스트 품질 정제 시작...")
        
        # agent.refine_subtitles()와 같은 새로운 함수를 호출하여 
        # all_segments의 'text' 필드를 LLM으로 처리하여 수정합니다.
        refined_segments = agent.refine_subtitles(all_segments, video_context=VIDEO_CONTEXT)
        
        # 정제된 세그먼트를 사용하여 자막 생성
        generate_full_subtitled_video(INPUT_VIDEO, refined_segments, OUTPUT_CLIPS_DIR)

# -----------------------------------------------------------
## 🌟 메인 실행 함수 (인수 처리)
# -----------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="AI Video Highlight and Subtitle Agent.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument(
        '--mode', 
        type=str, 
        required=True,
        choices=['highlight', 'subtitle'],
        help="실행 모드를 선택하세요.\n"
             "  - highlight: 하이라이트 분석 및 클립 3개 생성 (LLM, 오디오 피크 사용)\n"
             "  - subtitle: 전체 영상에 자막 통합 (STT만 사용)"
    )
    
    args = parser.parse_args()
    
    # 1. AI 에이전트 초기화
    agent = HighlightAgent()
    
    # 2. 오디오 추출 (두 모드 모두 STT를 위해 오디오 파일이 필요하며, 캐시 로직을 이용)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not os.path.exists(INPUT_VIDEO):
        print(f"⚠️ 경고: 입력 파일 {INPUT_VIDEO}을(를) 찾을 수 없습니다. 경로를 확인해주세요.")
        return
        
    if os.path.exists(OUTPUT_AUDIO):
        print(f"✅ 오디오 파일이 이미 존재합니다: {OUTPUT_AUDIO}. 추출을 건너뜁니다.")
    else:
        if not extract_audio(INPUT_VIDEO, OUTPUT_AUDIO):
            print("❌ 오디오 추출 실패. 종료합니다.")
            return

    # 3. 모드별 파이프라인 실행
    if args.mode == 'highlight':
        run_highlight_pipeline(agent, INPUT_VIDEO, OUTPUT_AUDIO, OUTPUT_CLIPS_DIR, VIDEO_CONTEXT)
    elif args.mode == 'subtitle':
        run_full_subtitle_pipeline(agent, INPUT_VIDEO, OUTPUT_AUDIO, OUTPUT_CLIPS_DIR)
    
    print("\n\n--- 프로그램 종료 ---")

if __name__ == "__main__":
    main()