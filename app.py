import os
import re
import requests
import speech_recognition as sr
from gtts import gTTS
import gradio as gr

# LangChain 관련 모듈
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

# ==========================================
# 1. API 키 및 LLM / Vector DB 설정
# ==========================================
os.environ["GOOGLE_API_KEY"] = "YOUR_API_KEY_HERE"

# 1) 임베딩 모델 (models/ 경로 제거)
embeddings = GoogleGenerativeAIEmbeddings(model="text-embedding-004")

# 2) Chroma Vector DB 로드 (참고 문서 2개 로드)
retriever = None
if os.path.exists("./chroma_db"):
    vectorstore = Chroma(
        persist_directory="./chroma_db",
        embedding_function=embeddings
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# 3) Gemini LLM
llm = ChatGoogleGenerativeAI(model="models/gemini-2.5-flash", temperature=0.5)

# ==========================================
# 2. 페르소나 프롬프트
# ==========================================
persona_prompts = {
    "기본 비서형": "당신은 정중하고 친절한 AI 퍼스널 스타일리스트 비서입니다.",
    "쉬운 설명형": "당신은 친근한 동네 형/누나 스타일로 친근하고 다정하게 대화하는 패션 조언자입니다.",
    "AI 강사형": "당신은 논리적이고 전문적인 패션 에디터이자 스타일 전문 강사입니다.",
    "상담원형": "당신은 백화점 VIP 퍼스널 쇼퍼입니다. '안녕하십니까 고객님'으로 인사를 시작하세요."
}

# ==========================================
# 3. 음성 인식 + TTS
# ==========================================
def process_audio(audio_path):
    if not audio_path:
        return ""
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
            return recognizer.recognize_google(audio_data, language="ko-KR")
    except Exception:
        return ""

def clean_text_for_tts(text):
    """음성 읽기에서 마크다운 특수문자 제거"""
    cleaned = re.sub(r'[*#\-_`~]', '', str(text))
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def create_tts(text):
    """mp3 경로 직접 반환"""
    try:
        speech_text = clean_text_for_tts(text)
        tts = gTTS(text=speech_text, lang="ko")
        mp3_path = os.path.join(os.getcwd(), "tts_output.mp3")
        tts.save(mp3_path)
        return mp3_path
    except Exception as e:
        print("TTS 오류:", e)
        return None

# ==========================================
# 4. Open-Meteo 실시간 날씨 API 연동
# ==========================================
def get_weather(location):
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1&language=ko&format=json"
        geo_res = requests.get(geo_url, timeout=3).json()
        
        if "results" in geo_res and len(geo_res["results"]) > 0:
            lat = geo_res["results"][0]["latitude"]
            lon = geo_res["results"][0]["longitude"]
        else:
            lat, lon = 37.5665, 126.9780
            
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        w_res = requests.get(weather_url, timeout=3).json()
        
        temp = w_res["current_weather"]["temperature"]
        return f"현재 {location}의 기온은 {temp}°C입니다."
    except Exception:
        return f"{location} 실시간 날씨 조회 (기온: 20°C 기준)"

# ==========================================
# 5. 메인 파이프라인 (상세 답변 구성)
# ==========================================
def answer_pipeline(user_message, voice_input, history, persona_choice, location_choice):
    if history is None:
        history = []

    query = user_message.strip() if user_message else ""
    if not query and voice_input:
        query = process_audio(voice_input)

    if not query:
        query = f"{location_choice} 날씨에 어울리는 데일리룩 추천해줘"

    # RAG 검색
    context_text = ""
    if retriever:
        try:
            docs = retriever.invoke(query)
            context_text = "\n".join([d.page_content for d in docs])
        except Exception:
            pass

    weather_info = get_weather(location_choice)
    persona_prompt = persona_prompts.get(persona_choice, persona_prompts["기본 비서형"])

    # 💡 프롬프트 수정: 풍부하고 구체적인 스타일링 조언 요청
    prompt = f"""
{persona_prompt}

[참고 지식]:
{context_text}

[날씨 정보]:
{weather_info}

[질문]:
{query}

위 날씨와 참고 지식을 바탕으로 사용자에게 친절하고 완성도 높은 코디 조언을 해주세요.
1. 현재 날씨 상황에 대한 간단한 인사 및 브리핑
2. 추천 스타일링 2가지 (상의, 하의, 신발, 액세서리/외투 상세 추천)
3. 해당 날씨에 주의해야 할 팁이나 스타일링 포인트

자연스럽고 풍부하게 설명해 주세요.
"""

    try:
        response = llm.invoke(prompt)
        bot_reply = response.content if hasattr(response, "content") else str(response)
    except Exception as e:
        bot_reply = f"오류 발생: {e}"

    # TTS 음성 파일 생성
    audio_file_path = create_tts(bot_reply)

    history.append({"role": "user", "content": query})
    history.append({"role": "assistant", "content": bot_reply})

    return history, audio_file_path, ""

# ==========================================
# 6. Gradio UI
# ==========================================
with gr.Blocks(title="웨더룩") as demo:
    gr.Markdown("# 👔 웨더룩 (WeatherLook) - AI 음성 패션 스타일리스트")

    with gr.Row():
        persona_choice = gr.Dropdown(
            choices=list(persona_prompts.keys()),
            value="기본 비서형",
            label="페르소나 선택"
        )
        location_choice = gr.Dropdown(
            choices=["Seoul", "Busan", "Incheon", "Daegu", "Gwangju"],
            value="Seoul",
            label="지역 선택"
        )

    chatbot = gr.Chatbot(label="대화창")

    with gr.Row():
        text_input = gr.Textbox(placeholder="질문을 입력하세요...", label="텍스트 입력")
        audio_input = gr.Audio(sources=["microphone"], type="filepath", label="음성 입력")

    audio_output = gr.Audio(label="AI 음성 응답", autoplay=True, type="filepath")
    submit_btn = gr.Button("질문하기", variant="primary")

    submit_btn.click(
        fn=answer_pipeline,
        inputs=[text_input, audio_input, chatbot, persona_choice, location_choice],
        outputs=[chatbot, audio_output, text_input]
    )

demo.launch(share=True)