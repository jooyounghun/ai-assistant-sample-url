"""
Simple Python AI Chatbot (Google Gemini API) - Streamlit Version with Redis
----------------------------------------------------------------------------
- 실행: streamlit run app.py
- 사용자로부터 API 키를 입력받아 대화가 가능
- Redis를 사용하여 대화 기록을 영구 저장
- pip install google-genai streamlit redis 필요

주의: 실제 서비스에서는 API 키를 안전하게 관리하세요.
"""

import streamlit as st
import redis
import json
import hashlib
from google import genai
from datetime import datetime

# 페이지 설정
st.set_page_config(
    page_title="🧠 Gemini AI Chatbot",
    page_icon="🧠",
    layout="wide"
)

# Redis 연결 함수
@st.cache_resource
def get_redis_client():
    """Redis 클라이언트를 생성하고 반환"""
    try:
        r = redis.Redis(
            host='localhost',
            port=6379,
            db=0,
            decode_responses=True,
            socket_connect_timeout=5
        )
        r.ping()  # 연결 테스트
        return r
    except redis.ConnectionError:
        return None

# 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "api_key" not in st.session_state:
    st.session_state.api_key = None
if "client" not in st.session_state:
    st.session_state.client = None
if "user_id" not in st.session_state:
    # Streamlit 세션 ID를 기반으로 사용자 ID 생성
    st.session_state.user_id = hashlib.md5(
        str(st.session_state.get('_session_id', 'default')).encode()
    ).hexdigest()[:12]
if "redis_client" not in st.session_state:
    st.session_state.redis_client = get_redis_client()

# Redis에서 대화 기록 불러오기
def load_messages_from_redis(user_id):
    """Redis에서 사용자의 대화 기록을 불러옵니다"""
    if not st.session_state.redis_client:
        return []
    
    try:
        key = f"chat:history:{user_id}"
        messages_json = st.session_state.redis_client.get(key)
        if messages_json:
            return json.loads(messages_json)
    except Exception as e:
        st.error(f"Redis에서 데이터 불러오기 실패: {e}")
    return []

# Redis에 대화 기록 저장하기
def save_messages_to_redis(user_id, messages):
    """사용자의 대화 기록을 Redis에 저장합니다"""
    if not st.session_state.redis_client:
        return False
    
    try:
        key = f"chat:history:{user_id}"
        messages_json = json.dumps(messages, ensure_ascii=False)
        st.session_state.redis_client.set(key, messages_json)
        # 메타데이터 저장 (마지막 업데이트 시간)
        meta_key = f"chat:meta:{user_id}"
        st.session_state.redis_client.set(
            meta_key, 
            datetime.now().isoformat()
        )
        return True
    except Exception as e:
        st.error(f"Redis에 데이터 저장 실패: {e}")
        return False

# 앱 시작 시 Redis에서 대화 기록 불러오기
if not st.session_state.messages and st.session_state.redis_client:
    loaded_messages = load_messages_from_redis(st.session_state.user_id)
    if loaded_messages:
        st.session_state.messages = loaded_messages

# 사이드바에 API 키 입력
with st.sidebar:
    st.title("⚙️ 설정")
    
    # Redis 연결 상태 표시
    st.markdown("### 🔌 Redis 연결 상태")
    if st.session_state.redis_client:
        try:
            st.session_state.redis_client.ping()
            st.success("✅ Redis 연결됨")
        except:
            st.error("❌ Redis 연결 실패")
            st.session_state.redis_client = None
    else:
        st.error("❌ Redis 연결 안됨")
        st.info("💡 Docker로 Redis를 실행하세요: `docker-compose up -d`")
    
    st.markdown("---")
    
    api_key = st.text_input(
        "API Key를 입력하세요:",
        type="password",
        value=st.session_state.api_key if st.session_state.api_key else "",
        help="Google Gemini API 키를 입력하세요"
    )
    
    if st.button("API Key 저장"):
        if api_key.strip():
            st.session_state.api_key = api_key.strip()
            try:
                st.session_state.client = genai.Client(api_key=api_key.strip())
                st.success("✅ API Key가 저장되었습니다!")
                st.rerun()
            except Exception as e:
                st.error(f"❌ API Key 오류: {e}")
        else:
            st.error("❌ API Key를 입력해주세요.")
    
    st.markdown("---")
    st.markdown("### 💾 대화 기록 관리")
    
    if st.button("대화 기록 초기화"):
        st.session_state.messages = []
        if st.session_state.redis_client:
            try:
                user_id = st.session_state.user_id
                st.session_state.redis_client.delete(f"chat:history:{user_id}")
                st.session_state.redis_client.delete(f"chat:meta:{user_id}")
                st.success("✅ 대화 기록이 초기화되었습니다!")
            except Exception as e:
                st.error(f"❌ 초기화 실패: {e}")
        st.rerun()
    
    # 사용자 ID 표시
    st.markdown(f"**사용자 ID:** `{st.session_state.user_id}`")
    
    # 저장된 메시지 수 표시
    if st.session_state.messages:
        st.info(f"💬 저장된 메시지: {len(st.session_state.messages)}개")
    
    st.markdown("---")
    st.markdown("### 📝 사용 방법")
    st.markdown("""
    1. Docker로 Redis 실행: `docker-compose up -d`
    2. 사이드바에 API Key를 입력하고 저장
    3. 아래 입력창에 메시지를 입력
    4. Enter를 눌러 전송
    5. 대화 기록은 Redis에 자동 저장됩니다
    """)

# 메인 영역
st.title("🧠 Gemini AI Chatbot")
st.markdown("---")

# API Key 확인
if not st.session_state.api_key or not st.session_state.client:
    st.warning("⚠️ 사이드바에서 API Key를 입력하고 저장해주세요.")
    st.stop()

# 대화 기록 표시
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 사용자 입력 받기
if prompt := st.chat_input("메시지를 입력하세요..."):
    # 사용자 메시지를 세션에 추가
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # 사용자 메시지를 Redis에 저장
    save_messages_to_redis(st.session_state.user_id, st.session_state.messages)
    
    # 사용자 메시지 표시
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # AI 응답 생성
    with st.chat_message("assistant"):
        with st.spinner("생성 중..."):
            try:
                # 대화 기록을 컨텍스트로 전달
                conversation_context = "\n".join([
                    f"{'User' if msg['role'] == 'user' else 'Assistant'}: {msg['content']}"
                    for msg in st.session_state.messages[-10:]  # 최근 10개 메시지만 사용
                ])
                
                response = st.session_state.client.models.generate_content(
                    model="gemini-3-pro-preview",
                    contents=conversation_context,
                )
                
                response_text = response.text
                st.markdown(response_text)
                
                # AI 응답을 세션에 추가
                st.session_state.messages.append({"role": "assistant", "content": response_text})
                
                # Redis에 대화 기록 저장
                save_messages_to_redis(st.session_state.user_id, st.session_state.messages)
                
            except Exception as e:
                error_message = f"❌ 오류 발생: {e}"
                st.error(error_message)
                st.session_state.messages.append({"role": "assistant", "content": error_message})
                # 에러 메시지도 저장
                save_messages_to_redis(st.session_state.user_id, st.session_state.messages)
