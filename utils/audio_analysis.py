# utils/audio_analysis.py

from pydub import AudioSegment
import json

def analyze_audio_volume(audio_path, window_sec=0.5, threshold_db=-25.0):
    """
    오디오 파일의 볼륨 피크를 분석하여 흥미로운 구간(멀티모달 시그널)을 식별합니다.
    """
    print(f"🔊 오디오 볼륨 분석 시작: {audio_path}")
    
    try:
        audio = AudioSegment.from_wav(audio_path)
        window_ms = int(window_sec * 1000)
        
        peak_events = []
        
        for i in range(0, len(audio), window_ms):
            segment = audio[i:i + window_ms]
            avg_db = segment.dBFS
            
            if avg_db > threshold_db:
                start_sec = i / 1000.0
                end_sec = min((i + window_ms) / 1000.0, len(audio) / 1000.0)
                
                peak_events.append({
                    "start_sec": round(start_sec, 2),
                    "end_sec": round(end_sec, 2),
                    "avg_db": round(avg_db, 2)
                })

        print("✅ 오디오 볼륨 분석 완료.")
        return peak_events

    except Exception as e:
        print(f"❌ 오디오 분석 오류 발생: {e}")
        return []