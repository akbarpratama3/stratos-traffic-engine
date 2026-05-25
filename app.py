import streamlit as st
import pandas as pd
import datetime
import os
import urllib.parse

# 1. PAGE CONFIGURATION
st.set_page_config(
    page_title="Traffic Command Center Marga Utama",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. CUSTOM CSS
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }
    
    .stApp { background-color: #f8fafc; }
    
    .route-card {
        background-color: #ffffff;
        border-radius: 15px;
        padding: 25px;
        margin-bottom: 20px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.02);
    }
    
    .status-badge {
        padding: 6px 14px;
        border-radius: 8px;
        color: white;
        font-weight: 700;
        font-size: 11px;
        letter-spacing: 0.5px;
        display: inline-block;
        margin-bottom: 12px;
        text-transform: uppercase;
    }

    .metric-label { color: #64748b; font-size: 12px; margin-bottom: 2px; }
    .metric-value { color: #0f172a; font-weight: 700; font-size: 15px; }
    
    .jam-info-box {
        background-color: #fff1f2;
        border-left: 4px solid #ef4444;
        padding: 10px 15px;
        border-radius: 5px;
        margin-top: 15px;
    }

    button[kind="primary"] {
        background-color: #0f172a !important;
        border: none;
    }
    </style>
    """, unsafe_allow_html=True)

DB_FILE = 'stratos_db.csv'
HISTORY_FILE = 'stratos_history.csv'

# 3. DATABASE FUNCTIONS
def init_db():
    cols = ['Route ID', 'Origin', 'Destination', 'Distance', 'Normal Duration', 'Real-time Duration', 'Delay', 'Status', 'Jam Location', 'Queue Length', 'Last Checked', 'Next Update', 'Monitoring', 'Maps Link']
    
    if not os.path.exists(DB_FILE):
        pd.DataFrame(columns=cols).to_csv(DB_FILE, index=False)
    else:
        try:
            df = pd.read_csv(DB_FILE)
            missing_cols = [col for col in cols if col not in df.columns]
            if missing_cols:
                for col in missing_cols:
                    df[col] = "-"
                df.to_csv(DB_FILE, index=False)
        except Exception:
            pass 

def delete_route(route_id):
    df = pd.read_csv(DB_FILE)
    df = df[df['Route ID'] != route_id]
    df.to_csv(DB_FILE, index=False)
    st.rerun()

init_db()

# 4. SIDEBAR
with st.sidebar:
    st.markdown("<br>", unsafe_allow_html=True)
    col_logo1, col_logo2, col_logo3 = st.columns([1, 3, 1])
    with col_logo2:
        try:
            st.image("Logo Marga Utama.png", use_container_width=True)
        except:
            st.image("https://cdn-icons-png.flaticon.com/512/854/854878.png", use_container_width=True)
    
    st.markdown("<h3 style='text-align: center; color: #0f172a;'>Traffic Center</h3>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray; font-size: 13px; margin-top: -15px;'>Marga Utama Operational Dashboard</p>", unsafe_allow_html=True)
    
    st.markdown("---")
    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()
    
    st.markdown("---")
    st.markdown("⏱️ **Monitoring Interval:**")
    st.markdown("""
    <div style="background-color: #eff6ff; padding: 15px; border-radius: 10px; border: 1px solid #bfdbfe;">
        <p style="margin:0; font-size:13px; color: #1e40af;">🟢 <b>NORMAL:</b> Every 1 Hour</p>
        <p style="margin:0; font-size:13px; color: #9a3412;">🟠 <b>INTENSE:</b> 30 Minutes</p>
        <p style="margin:0; font-size:13px; color: #991b1b;">🔴 <b>CRITICAL:</b> 15 Minutes</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.info("💡 System prioritizes arterial roads to detect vehicle spillover loads.")

# 5. MAIN CONTENT
st.markdown("<h2 style='color: #0f172a;'>🚦Routes Monitored System</h2>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["📊 Live Monitoring", "📜 Historical Data"])

with tab1:
    # Form Input
    with st.expander("➕ Add New Monitoring Route", expanded=False):
        with st.form("add_route"):
            c1, c2 = st.columns(2)
            with c1: ori = st.text_input("📍 Origin Point")
            with c2: dest = st.text_input("🏁 Destination Point")
            if st.form_submit_button("🚀 Start Monitoring", type="primary"):
                if ori and dest:
                    df = pd.read_csv(DB_FILE)
                    rid = f"R-{int(datetime.datetime.now().timestamp())}"
                    mlink = f"https://www.google.com/maps/dir/{urllib.parse.quote(ori)}/{urllib.parse.quote(dest)}"
                    new_data = {'Route ID': rid, 'Origin': ori, 'Destination': dest, 'Status': 'PENDING', 'Monitoring': 'ON', 'Maps Link': mlink}
                    df = pd.concat([df, pd.DataFrame([new_data])], ignore_index=True)
                    df.to_csv(DB_FILE, index=False)
                    st.success("Route successfully registered!")
                    st.rerun()

    # Cards Monitoring
    try:
        df_m = pd.read_csv(DB_FILE)
    except FileNotFoundError:
        df_m = pd.DataFrame()

    if not df_m.empty:
        st.markdown(f"#### 📋 Monitored Arterial Routes ({len(df_m)})")
        
        for i, row in df_m.iterrows():
            s = str(row['Status']).upper()
            color = "#10b981" if s == "NORMAL" else "#f59e0b" if s == "INTENSE" else "#ef4444" if s == "CRITICAL" else "#94a3b8"
            
            with st.container():
                # Card Header - HTML diratakan ke tepi kiri untuk mencegah masalah code block
                html_card = f"""
                    <div class="route-card">
                    <span class="status-badge" style="background-color: {color};">{s}</span>
                    <div style="margin-bottom: 25px; margin-top: 10px;">
                    <div style="display: flex; align-items: center; margin-bottom: 5px;">
                    <div style="width: 35px; height: 35px; background: #ecfdf5; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-right: 15px;">
                    <span style="font-size: 18px;">📍</span>
                    </div>
                    <div>
                    <small style="color: #64748b; font-weight: 700; font-size: 10px; text-transform: uppercase; display: block; letter-spacing: 0.5px;">Origin Point</small>
                    <span style="font-weight: 600; color: #0f172a; font-size: 15px;">{row['Origin']}</span>
                    </div>
                    </div>
                    <div style="margin-left: 17px; border-left: 2px dashed #e2e8f0; height: 20px; margin-top: -5px; margin-bottom: -5px;"></div>
        
                    <div style="display: flex; align-items: center;">
                    <div style="width: 35px; height: 35px; background: #fff1f2; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-right: 15px;">
                    <span style="font-size: 18px;">🏁</span>
                    </div>
                    <div>
                    <small style="color: #64748b; font-weight: 700; font-size: 10px; text-transform: uppercase; display: block; letter-spacing: 0.5px;">Destination Point</small>
                    <span style="font-weight: 600; color: #0f172a; font-size: 15px;">{row['Destination']}</span>
                    </div>
                    </div>
                    </div>
                    <p style="color:#64748b; font-size:12px; margin-bottom:20px;">ID: {row['Route ID']} | Checked: {row.get('Last Checked', '-') if pd.notna(row.get('Last Checked', '-')) else '-'}</p>
    
                    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;">
                    <div><p class="metric-label">📏 Distance</p><p class="metric-value">{row.get('Distance', '-') if pd.notna(row.get('Distance', '-')) else '-'}</p></div>
                    <div><p class="metric-label">⏱️ Normal</p><p class="metric-value">{row.get('Normal Duration', '-') if pd.notna(row.get('Normal Duration', '-')) else '-'}</p></div>
                    <div><p class="metric-label">🏎️ Real-time</p><p class="metric-value">{row.get('Real-time Duration', '-') if pd.notna(row.get('Real-time Duration', '-')) else '-'}</p></div>
                    <div><p class="metric-label">⚠️ Delay</p><p class="metric-value" style="color:{color};">{row.get('Delay', '-') if pd.notna(row.get('Delay', '-')) else '-'}</p></div>
                    </div>
                    </div>
                """
                st.markdown(html_card, unsafe_allow_html=True)
                
                jam_loc = row.get('Jam Location', '-')
                q_len = row.get('Queue Length', '-')
                maps_link = row.get('Maps Link', '#')

                c_macet, c_map, c_del = st.columns([3, 1, 1])
                
                with c_macet:
                    if pd.notna(jam_loc) and str(jam_loc).strip() not in ["-", "None", ""]:
                        html_jam = f"""
                        <div class="jam-info-box">
                        <p style="margin:0; font-size:13px; color:#991b1b;"><b>📍 Jam Location:</b> {jam_loc}</p>
                        <p style="margin:0; font-size:13px; color:#991b1b;"><b>📏 Queue Length:</b> {q_len if pd.notna(q_len) else '-'}</p>
                        </div>
                        """
                        st.markdown(html_jam, unsafe_allow_html=True)
                    else:
                        st.markdown("<p style='color: #10b981; font-size: 13px; margin-top:10px;'>✅ No significant delays on this route.</p>", unsafe_allow_html=True)
                
                with c_map:
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.link_button("🗺️ Open Maps", str(maps_link), use_container_width=True)
                
                with c_del:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("🗑️ Delete", key=f"del_{row['Route ID']}", use_container_width=True):
                        delete_route(row['Route ID'])
                
                st.markdown("<hr style='border: 0.5px solid #f1f5f9; margin: 10px 0 30px 0;'>", unsafe_allow_html=True)
    else:
        st.info("No active arterial routes.")

with tab2:
    st.markdown("<h4 style='color: #334155;'>History Data</h4>", unsafe_allow_html=True)
    
    if os.path.exists(HISTORY_FILE):
        df_history = pd.read_csv(HISTORY_FILE).sort_values(by='Timestamp', ascending=False)
        
        search = st.text_input("🔍 Search history (Type route name or status)")
        if search:
            df_history = df_history[df_history.astype(str).apply(lambda x: x.str.contains(search, case=False)).any(axis=1)]
        
        st.dataframe(
            df_history,
            column_config={
                "Maps Link": st.column_config.LinkColumn("🗺️ Google Maps", display_text="Open Route")
            },
            use_container_width=True, 
            hide_index=True
        )
    else:
        st.info("No history data saved yet.")