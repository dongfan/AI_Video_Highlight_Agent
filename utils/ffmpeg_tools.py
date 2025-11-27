# utils/ffmpeg_tools.py

import subprocess
import os

def extract_audio(video_path, output_audio_path):
    """FFmpeg를 사용하여 영상 파일에서 AI 분석용 오디오(.wav)를 추출합니다."""
    print(f"🚀 오디오 추출 시작: {video_path}")

    # FFmpeg 명령어 구성: 16kHz, 모노 WAV 포맷으로 추출
    # -ac 1: 모노 채널
    # -ar 16000: 샘플링 레이트 16kHz (Whisper 표준)
    # 🌟🌟🌟 추가: -b:a 192k 또는 320k 로 비트레이트를 높여 품질 개선 🌟🌟🌟
    # 192k는 CD 품질에 가까우며, 16kHz 샘플링 레이트에서 충분히 높습니다.
    ffmpeg_command = [
        'ffmpeg',
        '-y', 
        '-i', video_path,
        '-vn',
        '-ac', '1',
        '-ar', '16000',
        '-af', 'anlmdn', # ⬅️ 노이즈 감소 필터 추가
        '-b:a', '192k',    # 오디오 비트레이트 192 kbps 설정 (품질 개선)
        '-acodec', 'pcm_s16le',
        output_audio_path
    ]

    try:
        subprocess.run(ffmpeg_command, 
                       capture_output=True, 
                       text=True, 
                       check=True)
        print(f"✅ 오디오 추출 완료: {output_audio_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg 오디오 추출 오류: {e.stderr}")
        return False
    except FileNotFoundError:
        print("❌ 오류: FFmpeg 실행 파일을 찾을 수 없습니다. PATH를 확인하세요.")
        return False

def extract_video_clip(input_video_path, output_clip_path, start_sec, end_sec):
    """FFmpeg를 사용하여 지정된 시간 구간의 비디오 클립을 추출합니다."""
    print(f"🎥 클립 추출 시작: {start_sec}s 부터 {end_sec}s 까지")
    
    duration_sec = end_sec - start_sec

    # -c copy를 사용하여 빠른 복사 및 추출
    ffmpeg_command = [
        'ffmpeg',
        '-i', input_video_path,
        '-ss', str(start_sec),
        '-t', str(duration_sec),
        '-c', 'copy',
        output_clip_path,
        '-y'
    ]

    try:
        subprocess.run(ffmpeg_command, 
                       capture_output=True, 
                       text=True, 
                       check=True)
        print(f"✅ 클립 추출 완료: {output_clip_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg 클립 추출 오류: {e.stderr}")
        return False
    except FileNotFoundError:
        return False

def integrate_subtitles(input_video_path, srt_path, output_video_path):
    print(f"🖋️ 자막 통합 시작: {srt_path}")
    
    # --- 1. 경로 포맷팅 ---
    # SRT 파일 경로 포맷팅 (FFmpeg 호환을 위해 슬래시(/) 사용)
    abs_srt_path = os.path.abspath(srt_path).replace('\\', '/')
    
    # -------------------------------------------------------------------
    
    # FFmpeg 명령어 구성: Fontfile 옵션 완전히 제거
    ffmpeg_command = [
        'ffmpeg',
        '-i', input_video_path,
        
        '-vf', 
        f"subtitles='{abs_srt_path}':force_style='Fontsize=22,PrimaryColour=&HFFFFFF,BorderStyle=3,Outline=2,Shadow=1,MarginV=30'",
        
        # -------------------------------------------------------------------
        
        '-c:a', 'copy',
        output_video_path,
        '-y'
    ]

    print(f"DEBUG: FFmpeg Command: {' '.join(ffmpeg_command)}")
    
    try:
        # ... (subprocess.run 실행 로직 유지) ...
        result = subprocess.run(ffmpeg_command, 
                       capture_output=True, 
                       text=True, 
                       check=True)
        print(f"✅ 자막 통합 완료: {output_video_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg 자막 통합 오류 (코드: {e.returncode}):")
        print("--- STDERR ---")
        print(e.stderr) 
        return False
    except Exception as e:
        print(f"❌ 예외 발생: {e}")
        return False