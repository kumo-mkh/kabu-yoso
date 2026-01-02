import streamlit as st
import yfinance as yf
import google.generativeai as genai
from PIL import Image
import easyocr
import numpy as np
import re

# --- 設定 ---
GOOGLE_API_KEY = st.secrets["GOOGLE_API_KEY"]
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

if 'history' not in st.session_state:
    st.session_state.history = []

def add_to_history(data):
    st.session_state.history = [item for item in st.session_state.history if item['code'] != data['code']]
    st.session_state.history.insert(0, data)
    if len(st.session_state.history) > 100:
        st.session_state.history.pop()

# --- メイン画面 ---
st.set_page_config(page_title="株価AI予測くん", layout="centered")

# 1. 検索・カメラ入力
col1, col2 = st.columns([4, 1])
with col1:
    search_input = st.text_input("", placeholder="社名 または 4桁コード", label_visibility="collapsed")
with col2:
    upload_file = st.file_uploader("📷", type=['png', 'jpg', 'jpeg'], label_visibility="collapsed")

target_code = ""
if search_input:
    with st.spinner('検索中...'):
        res = model.generate_content(f"「{search_input}」の4桁の銘柄コードだけ回答して。").text
        match = re.search(r'\d{4}', res)
        if match: target_code = match.group(0)

if upload_file:
    reader = easyocr.Reader(['en'])
    result = reader.readtext(np.array(Image.open(upload_file)), detail=0)
    for text in result:
        match = re.search(r'\d{4}', text)
        if match:
            target_code = match.group(0)
            break

if target_code:
    with st.spinner('AI分析中...'):
        try:
            ticker = f"{target_code}.T"
            stock = yf.Ticker(ticker)
            info = stock.info
            price = info.get('currentPrice') or info.get('regularMarketPrice')
            name = info.get('shortName', f"コード:{target_code}")
            prompt = f"銘柄:{name}({target_code})。価格:{price}円。明日の予測(上昇/下落)、理由、展開を分析して。"
            response = model.generate_content(prompt).text
            direction = "↑" if "上昇" in response[:30] else "↓"
            add_to_history({"code": target_code, "name": name, "price": price, "direction": direction, "result": response, "color": "#FF4B4B" if direction == "↑" else "#1C83E1"})
        except:
            st.error("エラーが発生しました。")

st.divider()

# --- 2. 履歴の絞り込み機能 ---
st.subheader("📋 予測履歴の絞り込み")
with st.expander("🔍 金額で絞り込む"):
    min_p, max_p = st.slider("株価の範囲（円）", 0, 20000, (0, 10000), step=100)
    filtered_history = [item for item in st.session_state.history if min_p <= item.get('price', 0) <= max_p]
    st.write(f"該当: {len(filtered_history)}件")

# 表示対象を切り替え
display_items = filtered_history if len(st.session_state.history) > 0 else []

if display_items:
    pages = (len(display_items) - 1) // 20 + 1
    page = st.select_slider("ページ", options=range(1, pages + 1)) if pages > 1 else 1
    for item in display_items[(page-1)*20 : page*20]:
        icon = f"<span style='color:{item['color']};'>{item['direction']}</span>"
        with st.expander(f"{item['name']} ({item['price']}円) {item['direction']}"):
            st.markdown(f"### 判定: {icon}", unsafe_allow_html=True)
            st.write(item['result'])
else:
    st.info("条件に合う履歴がありません。")
