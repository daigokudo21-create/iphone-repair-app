import streamlit as st
from openai import OpenAI
from PIL import Image
import base64
import pandas as pd
import json

st.set_page_config(page_title="🍎 iPhone修理AI", layout="centered")
st.title("🍎 iPhone修理利益AIツール（スマホアプリ版）")

# ====================== xAI API ======================
if "api_key" not in st.session_state:
    st.session_state.api_key = ""
api_key = st.sidebar.text_input("xAI APIキー", value=st.session_state.api_key, type="password")
if api_key:
    st.session_state.api_key = api_key
client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1") if api_key else None

# ====================== DB（iPhone X以上・arps最安） ======================
models = ["iPhone X", "iPhone XS", "iPhone XS Max", "iPhone XR", "iPhone 11", "iPhone 11 Pro", "iPhone 11 Pro Max",
          "iPhone 12", "iPhone 12 Pro", "iPhone 12 Pro Max", "iPhone 13", "iPhone 13 Pro", "iPhone 13 Pro Max",
          "iPhone 14", "iPhone 14 Pro", "iPhone 14 Pro Max", "iPhone 15", "iPhone 15 Pro", "iPhone 15 Pro Max",
          "iPhone 16", "iPhone 16 Pro", "iPhone 16 Pro Max"]

sell_db = { ... }  # 前回と同じ（省略せず全部コピーしてね）

parts_db = { ... }  # 前回と同じarps最安DB（省略せず全部コピー）

if "items" not in st.session_state:
    st.session_state.items = []

# ====================== タブ ======================
tab1, tab2 = st.tabs(["📱 単体利益計算", "🏆 利益ランキングリスト"])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        model = st.selectbox("機種", models)
        damage_select = st.selectbox("損傷部分", ["画面割れ", "バッテリー劣化", "アウトカメラ不良"])
    with col2:
        buy_price = st.number_input("ヤフオク買値（円）", min_value=1000, value=12000)
    
    # 損傷マッピング
    damage_map = {"画面割れ": "画面割れ", "バッテリー劣化": "バッテリー", "アウトカメラ不良": "アウトカメラ"}
    damage = damage_map.get(damage_select, damage_select)
    
    uploaded_file = st.file_uploader("損傷写真（Vision AI）", type=["jpg", "png", "jpeg"])
    vision_result = st.session_state.get("vision_result", "")
    
    if uploaded_file and client and st.button("🔍 Grok Vision分析"):
        with st.spinner("AI分析中..."):
            base64_image = base64.b64encode(uploaded_file.getvalue()).decode()
            response = client.chat.completions.create(
                model="grok-2-vision-1212",
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": "このiPhoneの損傷を詳細に分析。損傷部位と度合い（軽度/中度/重度）を日本語で。修理部品提案も。"},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                ]}], max_tokens=300)
            vision_result = response.choices[0].message.content
            st.session_state.vision_result = vision_result
            st.success("分析完了")
            st.write(vision_result)
    
    # 部品代計算（Visionで微調整）
    base_parts = parts_db.get(model, {}).get(damage, 8000)
    if "重度" in vision_result or "割れ" in vision_result:
        parts_price = int(base_parts * 1.2)
    elif "軽度" in vision_result:
        parts_price = int(base_parts * 0.9)
    else:
        parts_price = base_parts
    
    parts_price = st.number_input("部品代（arps最安）", value=parts_price)
    labor = st.number_input("工賃目安", value=3000)
    
    sell_price = sell_db.get(model, 40000)
    total_cost = buy_price + parts_price + labor
    profit = sell_price - total_cost
    
    st.subheader("📊 結果")
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("総コスト", f"{total_cost:,}円")
    col_b.metric("安全売値", f"{sell_price:,}円")
    col_c.metric("利益", f"{profit:,}円", delta=f"{profit:,}円" if profit > 0 else None)
    
    if profit > 10000:
        st.success("🚀 超買い！利益1万円超")
    elif profit > 5000:
        st.success("✅ 買い")
    elif profit > 0:
        st.warning("⚠️ 利益薄め")
    else:
        st.error("❌ 赤字注意")
    
    if st.button("📋 この商品をランキングリストに追加", type="primary"):
        st.session_state.items.append({
            "機種": model,
            "損傷": damage_select,
            "買値": buy_price,
            "部品代": parts_price,
            "工賃": labor,
            "売値": sell_price,
            "利益": profit,
            "Vision": vision_result[:50] + "..." if vision_result else "なし"
        })
        st.success("追加完了！ランキングタブで確認")

with tab2:
    st.subheader("🏆 利益ランキング（高利益順・自動ソート）")
    if st.button("🗑️ リスト全クリア"):
        st.session_state.items = []
        st.rerun()
    
    if st.session_state.items:
        df = pd.DataFrame(st.session_state.items)
        df = df.sort_values("利益", ascending=False)
        df = df[df["利益"] > 0]  # 利益0以下非表示
        
        st.dataframe(df.style.highlight_max(subset=["利益"], color="#00c853"), 
                     use_container_width=True, height=500)
        
        csv = df.to_csv(index=False).encode()
        st.download_button("📥 CSVダウンロード（Excelに貼り付け）", 
                          csv, "iphone_repair_list.csv", "text/csv")
        
        st.caption(f"現在の登録数: {len(st.session_state.items)}件")
    else:
        st.info("まだリストが空です。単体計算タブで商品を追加してください！")

# ====================== DB更新 ======================
with st.expander("🔄 arps部品DB手動更新（毎日ここで最新に）"):
    db_json = st.text_area("DB JSON", value=json.dumps(parts_db, indent=2, ensure_ascii=False), height=300)
    if st.button("更新保存"):
        parts_db = json.loads(db_json)
        st.success("更新完了！")

st.caption("※Yahoo!オークション自動検索は規約違反なので手動入力です。安全第一で利益ゲットしてください！")
