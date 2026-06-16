import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import plotly.express as px
import io

# ==========================================
# 1. KHỞI TẠO KẾT NỐI & CƠ SỞ DỮ LIỆU SQLite
# ==========================================
DB_NAME = "quan_ly_nhan_su_nm2.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tạo bảng Thông tin Nhân viên
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS nhan_vien (
            ma_nv TEXT PRIMARY KEY,
            ho_ten TEXT NOT NULL,
            phong_ban TEXT,
            chuc_vu TEXT,
            ngay_vao_lam TEXT,
            trang_thai TEXT DEFAULT 'Đang làm'
        )
    ''')
    
    # Tạo bảng Lịch sử thay đổi lương
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lich_su_luong (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_nv TEXT,
            so_quyet_dinh TEXT,
            ngay_ap_dung TEXT,
            muc_luong_moi REAL,
            ly_do TEXT,
            FOREIGN KEY (ma_nv) REFERENCES nhan_vien (ma_nv) ON DELETE CASCADE
        )
    ''')
    conn.commit()
    conn.close()

# Khởi chạy database
init_db()

# ==========================================
# 2. CẤU HÌNH GIAO DIỆN STREAMLIT
# ==========================================
st.set_page_config(page_title="V14 - Phân hệ HR NM2", layout="wide")
st.title("📊 Hệ thống Quản lý Nhân viên & Lịch sử Lương - Phân hệ NM2")

# Thanh điều hướng bên trái (Sidebar)
menu = ["Tổng quan & Thống kê", "Quản lý Nhân viên", "Cập nhật Lương", "Xuất Báo cáo Excel"]
choice = st.sidebar.selectbox("Chức năng hệ thống", menu)

# ==========================================
# MENU 1: TỔNG QUAN & THỐNG KÊ (BIỂU ĐỒ XU HƯỚNG)
# ==========================================
if choice == "Tổng quan & Thống kê":
    st.subheader("📈 Xu hướng & Chỉ số Nhân sự Tổng quan")
    
    conn = get_db_connection()
    df_nv = pd.read_sql_query("SELECT * FROM nhan_vien", conn)
    df_luong = pd.read_sql_query("""
        SELECT l.*, n.ho_ten, n.phong_ban 
        FROM lich_su_luong l 
        JOIN nhan_vien n ON l.ma_nv = n.ma_nv
        ORDER BY l.ngay_ap_dung ASC
    """, conn)
    conn.close()
    
    if df_nv.empty:
        st.info("Hệ thống chưa có dữ liệu nhân viên. Vui lòng thêm nhân viên mới tại mục 'Quản lý Nhân viên'.")
    else:
        # Khối hiển thị KPI nhanh
        col1, col2, col3 = st.columns(3)
        col1.metric("Tổng quy mô nhân sự", len(df_nv))
        col2.metric("Nhân viên đang làm việc", len(df_nv[df_nv['trang_thai'] == 'Đang làm']))
        col3.metric("Nhân sự đã nghỉ việc", len(df_nv[df_nv['trang_thai'] == 'Đã nghỉ']))
        
        st.markdown("---")
        
        # Biểu đồ đường trực quan hóa xu hướng biến động lương
        if not df_luong.empty:
            st.write("### Biểu đồ xu hướng thay đổi lương nhân viên")
            
            df_luong['ngay_ap_dung'] = pd.to_datetime(df_luong['ngay_ap_dung'])
            df_luong = df_luong.sort_values('ngay_ap_dung')
            
            fig = px.line(
                df_luong, 
                x='ngay_ap_dung', 
                y='muc_luong_moi', 
                color='ho_ten',
                hover_data=['so_quyet_dinh', 'ly_do'],
                labels={'ngay_ap_dung': 'Ngày áp dụng', 'muc_luong_moi': 'Mức lương (VNĐ)', 'ho_ten': 'Họ tên nhân viên'},
                markers=True,
                title="Diễn biến quá trình điều chỉnh lương tại phân hệ NM2"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Chưa phát sinh dữ liệu lịch sử thay đổi lương để vẽ biểu đồ xu hướng.")

# ==========================================
# MENU 2: QUẢN LÝ THÔNG TIN NHÂN VIÊN
# ==========================================
elif choice == "Quản lý Nhân viên":
    st.subheader("👤 Hồ sơ Thông tin Nhân viên")
    
    tab_list, tab_add = st.tabs(["Danh sách nhân sự", "Thêm hồ sơ mới"])
    
    with tab_list:
        conn = get_db_connection()
        df_nv = pd.read_sql_query("SELECT * FROM nhan_vien", conn)
        conn.close()
        
        if df_nv.empty:
            st.warning("Danh sách nhân viên hiện đang trống.")
        else:
            # Bộ lọc tìm kiếm nhanh
            search_query = st.text_input("Tìm kiếm nhanh (Nhập Họ tên hoặc Mã nhân viên):")
            if search_query:
                df_nv = df_nv[df_nv['ho_ten'].str.contains(search_query, case=False) | df_nv['ma_nv'].str.contains(search_query, case=False)]
            
            st.dataframe(df_nv, use_container_width=True)
            
    with tab_add:
        with st.form("form_them_nhan_vien", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                ma_nv = st.text_input("Mã nhân viên (*)")
                ho_ten = st.text_input("Họ và tên (*)")
                phong_ban = st.selectbox("Phòng ban/Bộ phận", ["Hành chính", "Kế toán", "Kinh doanh", "Sản xuất NM2", "Kỹ thuật"])
            with col2:
                chuc_vu = st.text_input("Chức vụ")
                ngay_vao_lam = st.date_input("Ngày vào làm", datetime.now())
                trang_thai = st.selectbox("Trạng thái lao động", ["Đang làm", "Đã nghỉ"])
                
            btn_save_nv = st.form_submit_button("Lưu thông tin nhân viên")
            
            if btn_save_nv:
                if not ma_nv.strip() or not ho_ten.strip():
                    st.error("Bắt buộc phải điền đầy đủ Mã nhân viên và Họ tên!")
                else:
                    try:
                        conn = get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute(
                            "INSERT INTO nhan_vien VALUES (?, ?, ?, ?, ?, ?)",
                            (ma_nv.strip(), ho_ten.strip(), phong_ban, chuc_vu, ngay_vao_lam.strftime('%Y-%m-%d'), trang_thai)
                        )
                        conn.commit()
                        conn.close()
                        st.success(f"Đã thêm thành công nhân sự: {ho_ten.strip()} ({ma_nv.strip()})")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Lỗi: Mã nhân viên này đã tồn tại trên hệ thống!")

# ==========================================
# MENU 3: ĐIỀU CHỈNH & THEO DÕI LỊCH SỬ LƯƠNG
# ==========================================
elif choice == "Cập nhật Lương":
    st.subheader("💰 Theo dõi & Điều chỉnh Lịch sử Lương")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    # Chỉ cho phép điều chỉnh lương cho nhân sự đang làm việc
    cursor.execute("SELECT ma_nv, ho_ten FROM nhan_vien WHERE trang_thai = 'Đang làm'")
    active_employees = cursor.fetchall()
    conn.close()
    
    if not active_employees:
        st.info("Không tìm thấy nhân viên đang làm việc. Vui lòng cập nhật trạng thái hồ sơ trước.")
    else:
        emp_dict = {f"{row['ma_nv']} - {row['ho_ten']}": row['ma_nv'] for row in active_employees}
        selected_emp_label = st.selectbox("Chọn nhân sự cần điều chỉnh lương:", list(emp_dict.keys()))
        ma_nv_selected = emp_dict[selected_emp_label]
        
        st.markdown("#### 📝 Nhập thông tin quyết định thay đổi lương")
        with st.form("form_cap_nhat_luong"):
            col1, col2 = st.columns(2)
            with col1:
                so_quyet_dinh = st.text_input("Số quyết định (Ví dụ: QĐ-2026/NM2-01)")
                muc_luong_moi = st.number_input("Mức lương mới (VNĐ)", min_value=0.0, step=500000.0, format="%.0f")
            with col2:
                ngay_ap_dung = st.date_input("Ngày bắt đầu áp dụng", datetime.now())
                ly_do = st.text_input("Lý do thay đổi", placeholder="Tăng định kỳ, Điều chuyển công tác, Thăng chức...")
                
            btn_save_luong = st.form_submit_button("Ghi nhận quyết định lương")
            
            if btn_save_luong:
                if not so_quyet_dinh.strip():
                    st.error("Vui lòng nhập Số quyết định để làm căn cứ lưu trữ!")
                else:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO lich_su_luong (ma_nv, so_quyet_dinh, ngay_ap_dung, muc_luong_moi, ly_do)
                        VALUES (?, ?, ?, ?, ?)
                    """, (ma_nv_selected, so_quyet_dinh.strip(), ngay_ap_dung.strftime('%Y-%m-%d'), muc_luong_moi, ly_do.strip()))
                    conn.commit()
                    conn.close()
                    st.success("Dữ liệu thay đổi lương đã được ghi nhận vào hệ thống!")
                    st.rerun()
                    
        st.markdown("---")
        st.markdown(f"#### 📜 Lịch sử diễn biến lương của: {selected_emp_label}")
        
        conn = get_db_connection()
        df_history = pd.read_sql_query("""
            SELECT so_quyet_dinh AS [Số Quyết Định], 
                   ngay_ap_dung AS [Ngày Áp Dụng], 
                   muc_luong_moi AS [Mức Lương Mới], 
                   ly_do AS [Lý Do Biến Động]
            FROM lich_su_luong 
            WHERE ma_nv = ? 
            ORDER BY ngay_ap_dung DESC
        """, conn, params=(ma_nv_selected,))
        conn.close()
        
        if df_history.empty:
            st.info("Nhân sự này hiện chưa ghi nhận lịch sử điều chỉnh lương.")
        else:
            # Định dạng hiển thị tiền tệ VNĐ cho dễ nhìn
            df_history['Mức Lương Mới'] = df_history['Mức Lương Mới'].apply(lambda x: f"{x:,.0f} VNĐ")
            st.table(df_history)

# ==========================================
# MENU 4: TRÍCH XUẤT BÁO CÁO EXCEL (ĐA SHEET)
# ==========================================
elif choice == "Xuất Báo cáo Excel":
    st.subheader("📥 Trích xuất Toàn bộ Cơ sở dữ liệu")
    st.write("Hệ thống tự động biên tập và đóng gói toàn bộ danh sách nhân viên cùng lịch sử lương thành file cấu trúc Excel nhiều sheet dữ liệu độc lập.")
    
    conn = get_db_connection()
    df_nv_export = pd.read_sql_query("SELECT * FROM nhan_vien", conn)
    df_luong_export = pd.read_sql_query("""
        SELECT l.ma_nv AS [Mã NV], n.ho_ten AS [Họ Tên], n.phong_ban AS [Phòng Ban], n.chuc_vu AS [Chức Vụ], 
               l.so_quyet_dinh AS [Số Quyết Định], l.ngay_ap_dung AS [Ngày Áp Dụng], 
               l.muc_luong_moi AS [Mức Lương Mới], l.ly_do AS [Lý Do]
        FROM lich_su_luong l
        JOIN nhan_vien n ON l.ma_nv = n.ma_nv
        ORDER BY l.ngay_ap_dung DESC
    """, conn)
    conn.close()
    
    if df_nv_export.empty:
        st.warning("Hiện tại cơ sở dữ liệu trống, không có thông tin để xuất báo cáo.")
    else:
        # Sử dụng BytesIO để xử lý ghi file Excel trực tiếp trên RAM (In-memory)
        excel_buffer = io.BytesIO()
        
        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            df_nv_export.to_excel(writer, sheet_name='Hồ sơ nhân viên', index=False)
            df_luong_export.to_excel(writer, sheet_name='Nhật ký thay đổi lương', index=False)
            
        excel_buffer.seek(0)
        
        st.download_button(
            label="🚀 Tải xuống Tập tin Excel Báo cáo Lương",
            data=excel_buffer,
            file_name=f"Bao_cao_nhan_su_luong_NM2_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        st.success("Tạo file thành công! Vui lòng nhấn nút phía trên để lưu tập tin về máy tính của bạn.")