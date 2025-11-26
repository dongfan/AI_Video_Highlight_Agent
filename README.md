AI 비디오 하이라이트 에이전트 (ai-video-highlight-agent)
이 프로젝트는 인공지능(AI)을 활용하여 긴 영상에서 자동으로 가장 흥미로운 하이라이트 구간을 분석하고, 해당 클립을 추출하는 파이프라인입니다. 음성 인식(STT) 정보와 오디오 볼륨 피크(멀티모달 데이터)를 통합하여 LLM(대규모 언어 모델)의 추론 능력으로 '킬링 파트'를 찾아냅니다.

✨ 주요 기능
자동 음성 인식 (STT): Whisper 모델을 사용하여 영상의 오디오를 텍스트 스크립트로 변환합니다.

멀티모달 분석: 영상 스크립트와 함께 오디오 볼륨 피크 데이터를 추출하여 LLM에 제공합니다. (큰 소리/환호/갑작스러운 변화 등 중요 이벤트 식별)

AI 하이라이트 추론: Google Gemini API를 활용하여 스크립트, 볼륨 피크, 영상의 맥락을 분석하고, 최적의 하이라이트 구간 3개의 시작 시간(start_sec)과 종료 시간(end_sec)을 초 단위로 추론합니다.

클립 자동 추출: FFmpeg 유틸리티를 사용하여 추론된 구간을 원본 영상에서 정확히 잘라내어 최종 하이라이트 클립을 생성합니다.

🛠️ 환경 설정 및 설치
프로젝트 실행을 위해 다음 환경이 필요합니다.

1. 전제 조건
Python 3.8 이상

Conda 또는 venv (가상 환경 권장)

FFmpeg 설치: 클립 추출 및 오디오 분석을 위해 시스템에 FFmpeg가 설치되어 있어야 합니다. (Windows, macOS, Linux에서 설치 후 PATH에 추가)

2. 가상 환경 설정
Bash

# 가상 환경 생성
conda create -n ai_editor_agent python=3.10
conda activate ai_editor_agent

# 필수 라이브러리 설치
pip install -r requirements.txt
# 또는 주요 라이브러리 개별 설치
pip install torch transformers accelerate librosa pydub ffmpeg-python google-genai
3. API 키 설정 (필수)
하이라이트 분석을 위해 Gemini API 키가 필요합니다. 발급받은 키를 GEMINI_API_KEY 환경 변수로 설정해야 합니다.

Bash

# Windows CMD
set GEMINI_API_KEY="YOUR_API_KEY_HERE"

# PowerShell
$env:GEMINI_API_KEY="YOUR_API_KEY_HERE"
🚀 프로젝트 실행 방법
1. 영상 준비
테스트할 영상 파일(*.mp4, *.mov 등)을 프로젝트의 input 폴더에 trailer.mp4 이름으로 저장합니다.

/ai-video-highlight-agent
└── /input
    └── trailer.mp4  <-- 여기에 테스트 영상을 저장
2. 파이프라인 실행
환경 변수가 설정된 동일한 터미널 세션에서 메인 파일을 실행합니다.

Bash

(ai_editor_agent) C:\ai-video-highlight-agent>python main.py
3. 실행 결과
프로그램 실행이 완료되면, 다음 경로에 최종 하이라이트 클립이 생성됩니다.

/ai-video-highlight-agent
└── /output
    └── highlight_1_...mp4
    └── highlight_2_...mp4
    └── highlight_3_...mp4
📂 프로젝트 구조
/ai-video-highlight-agent
├── main.py                   # 메인 실행 파일 (파이프라인 관리)
├── requirements.txt          # 필수 라이브러리 목록
├── /agent
│   └── ai_processor.py       # Whisper STT 및 Gemini LLM 분석 로직
├── /utils
│   └── ffmpeg_tools.py       # FFmpeg wrapper (오디오 추출, 클립 추출)
│   └── audio_analysis.py     # pydub을 이용한 오디오 볼륨 피크 분석
│   └── srt_tools.py          # (확장 단계에서 추가됨) SRT 자막 파일 생성 로직
├── /input                    # 원본 영상 입력 폴더
└── /output                   # 최종 하이라이트 클립 출력 폴더
⚙️ 주요 설정 변수 (main.py)
main.py 파일 상단의 다음 변수들을 수정하여 실행 환경을 조정할 수 있습니다.

변수,설명,예시
INPUT_VIDEO,입력 영상 파일 경로,'input/trailer.mp4'
OUTPUT_AUDIO,추출된 오디오 파일 임시 경로,'temp_data/trailer.wav'
VIDEO_CONTEXT,Gemini LLM에게 제공할 영상의 맥락,'고전 영화 예고편'