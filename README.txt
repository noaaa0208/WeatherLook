==================================================
[Weather-Look] 멀티모달 AI 음성 스타일리스트 프로젝트
==================================================

1. 프로젝트 개요
   - 사용자의 음성 질문(STT)과 실시간 날씨 데이터(Open-Meteo)를 바탕으로 
     Gemini 2.5 Flash 및 RAG(Chroma DB)를 활용해 맞춤형 코디를 추천하는 음성 비서 서비스입니다.

2. 환경 설정 및 실행 방법
   1) 라이브러리 설치:
      pip install -r requirements.txt

   2) API 키 설정:
      코드 내부 또는 환경변수에 Gemini API Key를 설정합니다.
      (GEMINI_API_KEY=your_api_key_here)

   3) RAG 데이터베이스 준비:
      드라이브의 'perso_knowledge.txt' 파일이 코드와 동일한 경로에 위치해야 합니다.

   4) 실행:
      python "웨더룩 3차 최종 코드.py" (또는 Gradio 실행 파일)

3. 주요 데이터 출처 및 라이선스
   - 날씨 데이터: Open-Meteo API (https://open-meteo.com/)
   - 벡터 DB: Chroma Vector DB (패션 지식 텍스트 임베딩)
   - 음성 합성/인식: Google SpeechRecognition (STT), gTTS (TTS)
   - LLM: Google Gemini 2.5 Flash
==================================================