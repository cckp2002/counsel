import streamlit as st
import google.generativeai as genai
import datetime

# --- 1. 페이지 기본 설정 ---
st.set_page_config(page_title="AI 마음상담실", page_icon="🌱")

# --- 2. 스타일링 (CSS 주입) ---
st.markdown("""
<style>
    .stApp { background-color: #fefae0; }
    .title { color: #606c38; font-family: 'Noto Sans KR'; font-weight: 700; }
    .chat-message { padding: 1rem; border-radius: 10px; margin-bottom: 10px; }
    .user-message { background-color: #dda15e; color: white; }
    .ai-message { background-color: #f0f0f0; color: black; }
</style>
""", unsafe_allow_html=True)

# --- 3. 상태 변수 초기화 (새로고침 해도 데이터 유지) ---
if "step" not in st.session_state:
    st.session_state.step = 1  # 1: 닉네임, 2: 감정선택, 3: 대화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "nickname" not in st.session_state:
    st.session_state.nickname = ""
if "emotion" not in st.session_state:
    st.session_state.emotion = ""

# --- 4. API 설정 (보안 핵심!) ---
# 로컬이나 클라우드 환경의 Secrets에서 키를 가져옵니다.
try:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
    model = genai.GenerativeModel('gemini-1.5-flash')
except Exception as e:
    st.error("API 키 설정이 필요합니다. 배포 가이드를 참고하세요.")
    st.stop()

# --- 5. 화면 로직 ---

# [단계 1] 닉네임 입력
if st.session_state.step == 1:
    st.markdown("<h1 class='title' style='text-align: center;'>마음상담실에 온 걸 환영해! 🌱</h1>", unsafe_allow_html=True)
    st.write("너를 어떻게 불러주면 좋을까? 별명을 알려줘.")
    
    nickname_input = st.text_input("별명 입력", placeholder="예) 행복한 토끼")
    
    if st.button("상담 시작하기", use_container_width=True):
        if nickname_input:
            st.session_state.nickname = nickname_input
            st.session_state.step = 2
            st.rerun()
        else:
            st.warning("별명을 입력해줘!")

# [단계 2] 감정 선택
elif st.session_state.step == 2:
    st.markdown(f"<h2 class='title' style='text-align: center;'>{st.session_state.nickname}, 지금 마음은 어때?</h2>", unsafe_allow_html=True)
    
    emotions = {
        "기쁨/희망": ["기뻐", "신나", "뿌듯해", "설레", "감사해"],
        "편안/안정": ["편안해", "따뜻해", "만족스러워"],
        "슬픔/우울": ["슬퍼", "우울해", "외로워", "지쳐"],
        "화남/분노": ["화나", "짜증나", "답답해", "억울해"],
        "불안/두려움": ["불안해", "초조해", "걱정돼"]
    }

    col1, col2 = st.columns(2)
    selected_emotion = None

    # 감정 버튼들 생성
    for category, items in emotions.items():
        st.write(f"**{category}**")
        cols = st.columns(len(items))
        for i, emo in enumerate(items):
            if cols[i].button(emo):
                selected_emotion = emo

    st.write("---")
    custom_emotion = st.text_input("여기에 없는 마음이라면 직접 알려줘")
    
    if st.button("대화 시작하기", type="primary", use_container_width=True):
        final_emotion = custom_emotion if custom_emotion else selected_emotion
        
        if final_emotion:
            st.session_state.emotion = final_emotion
            st.session_state.step = 3
            
            # 첫 메시지 자동 생성 및 저장
            first_msg = f"안녕, 내 이름은 {st.session_state.nickname}이야. 지금 내 감정은 '{final_emotion}'이야."
            st.session_state.messages.append({"role": "user", "content": first_msg})
            
            # AI의 첫 응답 받기
            with st.spinner("AI가 답변을 준비하고 있어..."):
                chat = model.start_chat(history=[])
                response = chat.send_message(
                    first_msg + 
                    "\n(시스템 지시: 너는 중학생 상담가 '마음이'야. 학생에게 공감해주고 반말을 사용해줘.)"
                )
                st.session_state.messages.append({"role": "model", "content": response.text})
            st.rerun()
        else:
            if not selected_emotion and not custom_emotion:
                st.warning("감정을 선택하거나 입력해줘!")

# [단계 3] 채팅 화면
elif st.session_state.step == 3:
    st.markdown("<h3 class='title'>🤖 AI 마음 친구</h3>", unsafe_allow_html=True)
    
    # 대화 기록 표시
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            # 첫 번째 시스템 설정용 메시지는 화면에 숨김 (선택 사항)
            if "내 이름은" in msg["content"] and "내 감정은" in msg["content"]:
                continue 
            st.chat_message("user").write(msg["content"])
        else:
            st.chat_message("assistant").write(msg["content"])

    # 사용자 입력
    if prompt := st.chat_input("여기에 이야기해줘..."):
        st.chat_message("user").write(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # AI 응답 생성
        with st.chat_message("assistant"):
            with st.spinner("생각 중..."):
                # 히스토리 구성
                history_for_api = [
                    {"role": "user" if m["role"] == "user" else "model", "parts": [m["content"]]}
                    for m in st.session_state.messages
                ]
                
                chat = model.start_chat(history=history_for_api[:-1])
                response = chat.send_message(
                    prompt + "\n(시스템 지시: 공감하고, 질문을 통해 스스로 생각하게 도와줘. 반말로 대답해.)"
                )
                st.write(response.text)
                st.session_state.messages.append({"role": "model", "content": response.text})

    # 상담 종료 버튼 (간단한 초기화)
    if st.button("상담 종료하기"):
        # 여기서 구글 시트 저장 로직 등을 추가할 수 있습니다.
        st.session_state.clear()
        st.rerun()