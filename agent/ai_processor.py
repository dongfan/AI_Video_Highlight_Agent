# agent/ai_processor.py (Gemini API 최종 수정 버전)

import json
import librosa
from transformers import pipeline
# Google GenAI 관련 import 추가
from google import genai
import os

# --- LLM 클라이언트 초기화 및 설정 ---
try:
    # 🌟🌟🌟 수정 2: genai.Client()에 api_key를 명시적으로 전달합니다. 🌟🌟🌟
    # 이렇게 하면 라이브러리가 자동으로 찾으려다가 실패하는 문제를 방지합니다.
    os.environ['GEMINI_API_KEY'] = "AIzaSyC8VG58BV21_5b1sElV0vuZ2rtjdkfxxwE"
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) 
    
    GEMINI_MODEL = "gemini-2.5-flash" 
    
    # 디버그 메시지
    print(f"DEBUG: Loaded API Key (first 5 chars): {os.getenv('GEMINI_API_KEY')[:5]}...") 
    print(f"✅ Gemini 클라이언트 초기화 완료. 모델: {GEMINI_MODEL}")
    
except Exception as e:
    print(f"❌ Gemini 클라이언트 초기화 오류: {e}")
    # 키가 설정되지 않은 경우를 위한 구체적인 안내
    print("\n[안내] 키 설정 문제:")
    print("1. 'set GEMINI_API_KEY=\"YOUR_KEY\"' 명령어에 따옴표가 포함되지 않았는지 확인하세요.")
    print("2. 'python main.py'를 실행한 터미널과 환경 변수를 설정한 터미널이 동일한지 확인하세요.")
    exit()

class HighlightAgent:
    def __init__(self, stt_model="openai/whisper-base"):
        print("✨ AI 에이전트 초기화 시작 (Gemini API 사용)...")
        self.stt_model = stt_model
        
        # 1. Whisper STT 파이프라인 초기화 (로컬에서 CPU/GPU 사용)
        self.speech_recognizer = pipeline(
            "automatic-speech-recognition", 
            model=self.stt_model, 
            device=-1 
        )
        print("✅ Whisper STT 로드 완료.")
        
        # 이전의 _load_llama_3_8b() 함수는 완전히 제거합니다.

    def get_transcript(self, audio_path):
        """오디오 파일을 텍스트 스크립트로 변환합니다."""
        print(f"🎤 스크립트 추출 시작: {audio_path}")
        try:
            audio_data, _ = librosa.load(audio_path, sr=16000) 
            
            # 🌟 수정: return_timestamps='word' 또는 'True'를 사용하여 세그먼트 정보를 받습니다.
            result = self.speech_recognizer(
                audio_data,
                chunk_length_s=30, 
                return_timestamps=True, # 문장 단위 타임스탬프 반환
                # 🌟 추가: 한국어 번역을 원할 경우 task='translate', language='en'을 사용
                # 현재는 한국어 대본이므로 language='ko'로 설정 (옵션)
                language='ko' 
            )
            
            # 전체 스크립트 (LLM 분석용)
            full_transcript = result['text'] 
            # 세그먼트 데이터 (자막 생성용)
            segments = result.get('chunks') or result.get('segments')
            
            print("✅ 스크립트 및 세그먼트 추출 완료.")
            return full_transcript, segments # 두 가지 정보를 모두 반환
            
        except Exception as e:
            print(f"❌ STT 오류 발생: {e}")
            return None

    def analyze_highlights(self, transcript, highlight_data, video_context):
        """
        Gemini API를 사용하여 스크립트와 멀티모달 데이터를 기반으로 하이라이트를 추론합니다.
        """
        print("🧠 Gemini API 하이라이트 분석 시작...")

        SYSTEM_PROMPT = (
            "당신은 영상 편집 전문가 AI 에이전트입니다. 당신의 임무는 주어진 스크립트, "
            "컨텍스트, 오디오 피크 정보를 분석하여, 가장 시청자의 흥미를 끌만한 '킬링파트'나 '핵심 정보 구간' 3개를 선별하고, "
            "각각의 시작 시간(start_sec)과 종료 시간(end_sec)을 정확히 초 단위로 "
            "추론하는 것입니다. **절대 다른 설명 없이 JSON 배열 형식으로만 응답해야 합니다.**"
        )
        
        USER_PROMPT = f"""
        [영상 컨텍스트]
        이 영상은 {video_context} 입니다.

        [스크립트와 오디오 피크 정보]
        --- 스크립트 ---
        {transcript}

        --- 오디오 피크 이벤트 (흥미 증폭 구간) ---
        {json.dumps(highlight_data, indent=2)} 

        당신이 추론한 하이라이트 3개를 다음 JSON 형식으로 출력하세요.
        ```json
        [
          {{"title": "하이라이트 1 제목", "start_sec": N, "end_sec": M}},
          {{"title": "하이라이트 2 제목", "start_sec": N, "end_sec": M}},
          {{"title": "하이라이트 3 제목", "start_sec": N, "end_sec": M}}
        ]
        ```
        """
        
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=[SYSTEM_PROMPT, USER_PROMPT],
                config=genai.types.GenerateContentConfig(
                    response_mime_type="application/json", # JSON 출력 강제 옵션
                )
            )

            # 응답 텍스트가 바로 JSON 문자열입니다.
            response_text = response.text.strip()
            highlights = json.loads(response_text)
            print("✅ LLM 분석 완료 (Gemini API 사용).")
            return highlights
            
        except Exception as e:
            print(f"❌ Gemini API 호출 또는 JSON 파싱 오류: {e}")
            return None
        
