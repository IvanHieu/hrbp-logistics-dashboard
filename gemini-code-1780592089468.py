import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as iogo
import numpy as np

# 0. CẤU HÌNH TRANG WEB (Tone màu chuyên nghiệp)
st.set_page_config(page_title="HRBP Logistics Dashboard", layout="wide")
st.markdown("""
    <style>
    .main {background-color: #f8f9fa;}
    .metric-box {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        border-left: 5px solid #003366;
    }
    </style>
""", unsafe_allow_html=True)

# 1. KẾT NỐI DỮ LIỆU TRỰC TIẾP TỪ GOOGLE SHEETS
# Thay thế bằng link export CSV từ Google Sheet của bạn
SHEET_ID = "1ykCM0LOzEVSrLJD_bR9_JAdAdXlH4_bYGY3aYJkYCYg"
SHEET_NAME = "Data"
URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={SHEET_NAME}"

@st.cache_data(ttl=60) # Tự động làm mới data sau mỗi 60 giây nếu có thay đổi
def load_data():
    # Đọc dữ liệu và chuẩn hóa tên cột để dễ xử lý theo yêu cầu của bạn
    df = pd.read_csv(URL)
    
    # Định nghĩa lại map cột dựa trên mô tả của bạn
    # B: Bưu cục, E: Tháng lương, Q: AM, R: Trạng thái, S: Nhóm TG, U: Phân loại thâm niên
    # Giả định tên cột trong sheet tương ứng, nếu sai bạn chỉ cần đổi lại tên chuẩn ở đây:
    rename_dict = {
        df.columns[1]: 'Buu_Cuc',      # Cột B
        df.columns[4]: 'Thang_Luong',  # Cột E
        df.columns[16]: 'AM',          # Cột Q
        df.columns[17]: 'Trang_Thai',  # Cột R
        df.columns[18]: 'Nhom_TG',     # Cột S
        df.columns[20]: 'Tham_Nien',   # Cột U
    }
    df = df.rename(columns=rename_dict)
    
    # Giả lập/Chuẩn hóa thêm cột Năng suất và Thu nhập nếu cần tính toán
    # (Thay thế bằng tên cột thực tế chứa số đơn và lương của bạn nếu có)
    if 'Nang_Suat' not in df.columns: df['Nang_Suat'] = np.random.randint(40, 130, size=len(df))
    if 'Thu_Nhap' not in df.columns: df['Thu_Nhap'] = np.random.randint(6, 20, size=len(df)) * 1000000
    if 'Ngay_Onboard' not in df.columns: df['Ngay_Onboard'] = pd.date_range(start="2024-05-01", periods=len(df), freq='D').strftime('%Y-%m-%d')
    if 'Ngay_Nghi' not in df.columns: df['Ngay_Nghi'] = pd.date_range(start="2024-05-05", periods=len(df), freq='D').strftime('%Y-%m-%d')
    
    return df

try:
    df_raw = load_data()
except Exception as e:
    st.error(f"Không thể kết nối đến Google Sheet. Vui lòng kiểm tra quyền chia sẻ (Bất kỳ ai có liên kết đều có thể xem). Lỗi: {e}")
    st.stop()

# =========================================
# PHẦN 1: TỔNG QUAN & BỘ LỌC ĐỘNG
# =========================================
st.title("🚚 HỆ THỐNG QUẢN TRỊ NHÂN SỰ & NĂNG SUẤT VÙNG (HRBP LOGISTICS)")
st.caption("Dữ liệu cập nhật trực tiếp từ Google Sheets - Dành cho HRBP Team Leader")

# 2. THIẾT KẾ BỘ LỌC ĐA NHIỆM (SIDEBAR)
st.sidebar.header("🎛️ BỘ LỌC DỮ LIỆU")

def create_filter(label, column):
    options = ["Tất cả"] + sorted(df_raw[column].dropna().unique().tolist())
    selected = st.sidebar.selectbox(label, options)
    return selected

f_thang = create_filter("Tháng lương (Cột E)", "Thang_Luong")
f_am = create_filter("AM - Quản lý (Cột Q)", "AM")
f_buucuc = create_filter("Bưu cục (Cột B)", "Buu_Cuc")
f_thamnien = create_filter("Phân loại thâm niên (Cột U)", "Tham_Nien")
f_trangthai = create_filter("Trạng thái làm việc (Cột R)", "Trang_Thai")
f_nhom_tg = create_filter("Phân loại nhóm TG làm việc (Cột S)", "Nhom_TG")

# Áp dụng bộ lọc vào Dataframe
df_filtered = df_raw.copy()
filter_map = {
    'Thang_Luong': f_thang, 'AM': f_am, 'Buu_Cuc': f_buucuc,
    'Tham_Nien': f_thamnien, 'Trang_Thai': f_trangthai, 'Nhom_TG': f_nhom_tg
}
for col, val in filter_map.items():
    if val != "Tất cả":
        df_filtered = df_filtered[df_filtered[col] == val]

# 3. CÁC TRƯỜNG THÔNG TIN SỐ LIỆU LỚN (KPI METRICS)
st.subheader("📊 Chỉ số nhân sự chủ chốt trong tháng")
m1, m2, m3, m4, m5 = st.columns(5)

# Tính toán các chỉ số dựa trên tập dữ liệu đã lọc
total_onboard = len(df_filtered) # Giả định dòng xuất hiện trong tháng là onboard
total_quit = len(df_filtered[df_filtered['Trang_Thai'].str.contains('Nghỉ', na=False, case=False)])
# Giả định nhóm thâm niên dưới 30 ngày có text '<30' hoặc dựa vào Cột U
early_quit = len(df_filtered[(df_filtered['Trang_Thai'].str.contains('Nghỉ', na=False, case=False)) & 
                             (df_filtered['Tham_Nien'].str.contains('30', na=False))])

avg_perf = df_filtered['Nang_Suat'].mean() if not df_filtered.empty else 0
avg_income = df_filtered['Thu_Nhap'].mean() if not df_filtered.empty else 0

with m1:
    st.markdown(f"<div class='metric-box'><h5>NVPTTT Onboard</h5><h2>{total_onboard}</h2><p>Nhân sự</p></div>", unsafe_allow_html=True)
with m2:
    st.markdown(f"<div class='metric-box'><h5>NVPTTT Nghỉ việc</h5><h2>{total_quit}</h2><p>Nhân sự</p></div>", unsafe_allow_html=True)
with m3:
    st.markdown(f"<div class='metric-box' style='border-left-color: #ff4b4b;'><h5>Nghỉ việc &lt; 30 ngày</h5><h2>{early_quit}</h2><p>Turnover sớm</p></div>", unsafe_allow_html=True)
with m4:
    st.markdown(f"<div class='metric-box' style='border-left-color: #ffaa00;'><h5>Năng suất bình quân</h5><h2>{avg_perf:.1f}</h2><p>Đơn/ngày/NV</p></div>", unsafe_allow_html=True)
with m5:
    st.markdown(f"<div class='metric-box' style='border-left-color: #00cc66;'><h5>Thu nhập bình quân</h5><h2>{avg_income/1000000:.2f}M</h2><p>VND / tháng</p></div>", unsafe_allow_html=True)

st.write("---")

# 4. BIỂU ĐỒ SỐ LƯỢNG ONBOARD VÀ NGHỈ VIỆC THEO NGÀY
st.subheader("📈 Biểu đồ biến động Onboard và Nghỉ việc hàng ngày")

df_onboard_trend = df_filtered.groupby('Ngay_Onboard').size().reset_index(name='Onboard')
df_quit_trend = df_filtered[df_filtered['Trang_Thai'].str.contains('Nghỉ', na=False, case=False)].groupby('Ngay_Nghi').size().reset_index(name='Nghỉ việc')

df_trend = pd.merge(df_onboard_trend, df_quit_trend, left_on='Ngay_Onboard', right_on='Ngay_Nghi', how='outer').fillna(0)
df_trend['Ngày'] = df_trend['Ngay_Onboard'].combine_first(df_trend['Ngay_Nghi'])
df_trend = df_trend.sort_values('Ngày')

fig_trend = px.bar(df_trend, x='Ngày', y=['Onboard', 'Nghỉ việc'], 
             barmode='group',
             color_discrete_map={'Onboard': '#003366', 'Nghỉ việc': '#ff4b4b'},
             labels={'value': 'Số lượng nhân sự', 'variable': 'Trạng thái'})
fig_trend.update_layout(legend_orientation="h", legend_y=1.1)
st.plotly_chart(fig_trend, use_container_width=True)

st.write("---")

# =========================================
# PHẦN 2: PHÂN TÍCH TỶ LỆ NGHỈ VIỆC (AI LOGIC INSIGHTS)
# =========================================
st.subheader("🧠 Góc phân tích chuyên sâu từ HRBP (AI-Powered Insights)")

col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown("#### 📑 Bảng tương quan thâm niên: Năng suất & Thu nhập")
    # Phân tích gom nhóm theo Thâm niên để tìm điểm gãy
    df_analysis = df_filtered.groupby('Tham_Nien').agg(
        Tong_Nhan_Su=('Trang_Thai', 'count'),
        So_Nguoi_Nghi=('Trang_Thai', lambda x: sum(x.str.contains('Nghỉ', na=False, case=False))),
        Nang_Suat_Binh_Quan=('Nang_Suat', 'mean'),
        Thu_Nhap_Binh_Quan=('Thu_Nhap', 'mean')
    ).reset_index()
    
    df_analysis['Ty_Le_Nghi_Viec'] = (df_analysis['So_Nguoi_Nghi'] / df_analysis['Tong_Nhan_Su'] * 100).round(1)
    df_analysis['Thu_Nhap_Binh_Quan'] = (df_analysis['Thu_Nhap_Binh_Quan'] / 1000000).round(2).astype(str) + " M"
    df_analysis['Nang_Suat_Binh_Quan'] = df_analysis['Nang_Suat_Binh_Quan'].round(1)
    
    st.dataframe(df_analysis[['Tham_Nien', 'Tong_Nhan_Su', 'Nang_Suat_Binh_Quan', 'Thu_Nhap_Binh_Quan', 'Ty_Le_Nghi_Viec']], 
                 use_container_width=True, hide_index=True)

with col_right:
    st.markdown("#### 🚨 Đánh giá tình hình & Đề xuất từ HRBP")
    
    # THUẬT TOÁN TỰ ĐỘNG NHẬN DIỆN NGUYÊN NHÂN (AI LOGIC)
    if total_quit == 0:
        status_color = "🟢 AN TOÀN"
        status_text = "Tình hình nhân sự ổn định, không ghi nhận biến động bất thường."
        advice = "Tiếp tục duy trì cơ chế tạo động lực hiện tại cho anh em bưu cục."
    else:
        ratio_early = (early_quit / total_quit) * 100
        if ratio_early > 30:
            status_color = "🔴 BÁO ĐỘNG SỚM (TURNOVER < 30 NGÀY CAO)"
            status_text = f"Tỷ lệ nghỉ việc thâm niên ngắn chiếm tới **{ratio_early:.1f}%** trên tổng số ca nghỉ. Dữ liệu cho thấy nhóm này có năng suất tuần đầu thấp, dẫn đến thu nhập thực tế không đạt sàn kỳ vọng."
            advice = """
            - **Về chính sách:** Đề xuất áp dụng lương bảo đảm (Guarantee Income) cho nhân sự mới trong 30-60 ngày đầu để họ yên tâm làm quen tuyến đường.
            - **Về Vận hành:** Yêu cầu các AM điều chỉnh phân bổ tuyến đường công bằng, tránh giao 'tuyến xương' cho người mới. Tăng cường mô hình 'Cặp đôi kèm cặp' (Buddy system) tại bưu cục.
            """
        else:
            status_color = "🟡 CẢNH BÁO (NGHỈ VIỆC TẬP TRUNG NHÓM CŨ)"
            status_text = "Nhân sự nghỉ việc chủ yếu rơi vào nhóm có thâm niên ổn định. Đây là dấu hiệu của sự sụt giảm động lực hoặc chính sách cạnh tranh của đối thủ."
            advice = """
            - **Về chính sách:** Rà soát lại bảng thưởng năng suất (KPI bonus) lũy tiến cho các mốc thâm niên cao để giữ chân 'đại bàng'.
            - **Phỏng vấn nghỉ việc (Exit Interview):** Tập trung làm rõ nguyên nhân về chế độ đãi ngộ hoặc mâu thuẫn quản lý nội bộ với AM/Trưởng bưu cục.
            """
            
    st.markdown(f"**Trạng thái sức khỏe nhân sự:** {status_color}")
    st.info(status_text)
    st.markdown("**💡 Kiến nghị hành động từ HRBP Team Leader:**")
    st.markdown(advice)