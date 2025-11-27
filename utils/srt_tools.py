# utils/srt_tools.py

def format_time(seconds):
    """SRT 형식에 맞게 시간을 포맷합니다: 00:00:00,000"""
    milliseconds = int((seconds % 1) * 1000)
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"

def create_srt_content(segments, clip_start_sec):
    """Whisper 세그먼트 데이터를 바탕으로 SRT 파일 내용을 생성합니다."""
    srt_content = ""
    for i, segment in enumerate(segments):
        if segment.get('timestamp') is None or len(segment['timestamp']) < 2:
            continue

        start_time = segment['timestamp'][0]
        end_time = segment['timestamp'][1]
        text = segment['text'].strip()

        if start_time is None or end_time is None:
            continue
        
        # 클립 시작 시간에 맞춰 상대 시간으로 조정
        relative_start = start_time - clip_start_sec
        relative_end = end_time - clip_start_sec

        # 시간이 음수이거나 (클립 시작 전에 대사가 시작된 경우) 클립 범위 밖이면 건너뜁니다.
        if relative_start < 0:
            relative_start = 0
        if relative_end <= 0:
            continue
            
        # SRT 블록 생성
        srt_content += f"{i + 1}\n"
        srt_content += f"{format_time(relative_start)} --> {format_time(relative_end)}\n"
        srt_content += f"{text}\n\n"
        
    return srt_content