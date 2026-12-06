import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

# ================= 1. CẤU HÌNH DỮ LIỆU & BẢNG MÀU ẤM ÁP =================
DB_NAME = "chi_tieu.db"  # File SQLite lưu dữ liệu chi tiêu ngay tại thư mục dự án

# Bảng màu phong cách ấm áp, dịu mắt (tông kem - nâu đất - cam ấm)
BG_NEN, BG_KHUNG, BG_O_NHAP = "#FAF4EC", "#F4EADF", "#FFFDF9"  # Nền chính, khung nhập, ô nhập/bảng
BG_XEN_KE, BG_HEADER, BG_CHON = "#FBF3E9", "#E9D6C3", "#ECC7AE"  # Dòng xen kẽ, tiêu đề cột, dòng chọn
VIEN_NHAT = "#DCCAB8"     # Viền nâu cát mềm mại cho ô nhập và khung bảng
MAU_CHU = "#4A3525"       # Chữ nâu cà phê đậm (ấm áp và dịu hơn màu đen thuần)
MAU_TIEU_DE = "#8B4513"   # Nâu đất nhấn mạnh tiêu đề chính và tên khung nhập
MAU_TONG = "#A64420"      # Cam đất nổi bật cho nhãn tổng chi tiêu

# ================= 2. XỬ LÝ DỮ LIỆU & LOGIC NGHIỆP VỤ (SQLITE) =================
def thuc_thi_sql(cau_lenh, tham_so=()):
    """Hàm dùng chung: mở SQLite, thực thi lệnh tạo/thêm/sửa/xóa rồi lưu và đóng kết nối."""
    conn = sqlite3.connect(DB_NAME)
    conn.cursor().execute(cau_lenh, tham_so)
    conn.commit()
    conn.close()

def khoi_tao_db():
    """Tạo bảng 'khoan_chi' trong SQLite nếu lần đầu chạy chưa có file dữ liệu."""
    thuc_thi_sql("""
        CREATE TABLE IF NOT EXISTS khoan_chi (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ten TEXT NOT NULL,
            so_tien REAL NOT NULL, danh_muc TEXT NOT NULL, ngay TEXT NOT NULL
        )
    """)

def doc_va_kiem_tra_form():
    """Đọc dữ liệu từ các ô nhập và kiểm tra hợp lệ (không rỗng, số tiền > 0)."""
    ten = entry_ten.get().strip()
    tien_str = entry_tien.get().strip().replace(",", "")  # Hỗ trợ nhập 50,000 hoặc 50000
    danh_muc, ngay = combo_danh_muc.get(), entry_ngay.get().strip()
    if not ten or not tien_str or not ngay:
        messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ dữ liệu!")
        return None
    try:
        so_tien = float(tien_str)
        if so_tien <= 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Lỗi nhập liệu", "Số tiền phải là một số dương!")
        return None
    return ten, so_tien, danh_muc, ngay

def tai_du_lieu(tu_khoa=""):
    """Truy vấn dữ liệu từ SQLite (lọc theo từ khóa nếu có) rồi nạp lại bảng và tổng tiền."""
    for row in tree.get_children():
        tree.delete(row)  # Xóa dòng cũ trên bảng để tránh bị lặp khi tải lại

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    if tu_khoa:
        # Dùng tham số ? (parameterized query) để tìm gần đúng theo tên hoặc danh mục an toàn
        cursor.execute(
            "SELECT * FROM khoan_chi WHERE ten LIKE ? OR danh_muc LIKE ? ORDER BY id DESC",
            (f"%{tu_khoa}%", f"%{tu_khoa}%"),
        )
    else:
        cursor.execute("SELECT * FROM khoan_chi ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    # Nạp từng dòng vào bảng kèm màu xen kẽ chẵn/lẻ và cộng dồn tổng chi tiêu
    tong_tien = 0
    for idx, r in enumerate(rows):
        tag_dong = "chan" if idx % 2 == 0 else "le"
        tree.insert("", tk.END, values=(r[0], r[1], f"{r[2]:,.0f}", r[3], r[4]), tags=(tag_dong,))
        tong_tien += r[2]
    lbl_tong.config(text=f"Tổng chi tiêu: {tong_tien:,.0f} VNĐ")

def them_khoan_chi():
    """Xử lý nút 'Thêm mới': kiểm tra dữ liệu hợp lệ rồi lưu bản ghi mới vào SQLite."""
    du_lieu = doc_va_kiem_tra_form()
    if du_lieu:
        thuc_thi_sql("INSERT INTO khoan_chi (ten, so_tien, danh_muc, ngay) VALUES (?, ?, ?, ?)", du_lieu)
        lam_moi_form()

def sua_khoan_chi():
    """Xử lý nút 'Cập nhật': sửa thông tin khoản chi đang được chọn trên bảng."""
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Chưa chọn", "Hãy chọn một dòng trên bảng để sửa!")
        return
    du_lieu = doc_va_kiem_tra_form()
    if not du_lieu:
        return
    item_id = tree.item(selected[0])["values"][0]
    ten, so_tien, danh_muc, ngay = du_lieu
    thuc_thi_sql("UPDATE khoan_chi SET ten=?, so_tien=?, danh_muc=?, ngay=? WHERE id=?", (ten, so_tien, danh_muc, ngay, item_id))
    lam_moi_form()
    messagebox.showinfo("Thành công", "Đã cập nhật khoản chi!")

def xoa_khoan_chi():
    """Xử lý nút 'Xóa': hỏi xác nhận rồi xóa khoản chi đang chọn khỏi SQLite."""
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Chưa chọn", "Hãy chọn một dòng trên bảng để xóa!")
        return
    if messagebox.askyesno("Xác nhận", "Bạn có chắc muốn xóa khoản chi này?"):
        item_id = tree.item(selected[0])["values"][0]
        thuc_thi_sql("DELETE FROM khoan_chi WHERE id=?", (item_id,))
        lam_moi_form()

def dat_gia_tri_o(o_nhap, gia_tri=""):
    """Xóa nội dung cũ trong ô Entry rồi điền giá trị mới vào."""
    o_nhap.delete(0, tk.END)
    if gia_tri:
        o_nhap.insert(0, gia_tri)

def chon_dong(event):
    """Đưa dữ liệu dòng vừa click trên bảng ngược lên các ô nhập để tiện xem/sửa."""
    selected = tree.selection()
    if not selected:
        return
    values = tree.item(selected[0])["values"]
    dat_gia_tri_o(entry_ten, values[1])
    dat_gia_tri_o(entry_tien, str(values[2]).replace(",", ""))  # Bỏ dấu phẩy ngăn nghìn khi sửa lại
    combo_danh_muc.set(values[3])
    dat_gia_tri_o(entry_ngay, values[4])

def lam_moi_form():
    """Đưa các ô nhập về mặc định, xóa từ khóa tìm kiếm và tải lại toàn bộ danh sách."""
    dat_gia_tri_o(entry_ten)
    dat_gia_tri_o(entry_tien)
    combo_danh_muc.current(0)
    dat_gia_tri_o(entry_ngay, datetime.now().strftime("%d/%m/%Y"))
    dat_gia_tri_o(entry_tim)
    tree.selection_remove(tree.selection())
    tai_du_lieu()

# ================= 3. XÂY DỰNG GIAO DIỆN ẤM ÁP (TKINTER) =================
def tao_o_nhap(cha, do_rong):
    """Tạo ô nhập liệu nền kem nhẹ, viền nâu dịu và đổi màu viền khi đang focus."""
    return tk.Entry(
        cha, width=do_rong, font=("Segoe UI", 10), bg=BG_O_NHAP, fg=MAU_CHU,
        insertbackground=MAU_CHU, relief="flat", highlightthickness=1,
        highlightbackground=VIEN_NHAT, highlightcolor="#9F5934",
    )

def tao_nut(cha, chu, mau_nen, mau_nhan, lenh):
    """Tạo nút bấm phẳng theo tông màu ấm, chữ kem sáng rõ nét và con trỏ bàn tay."""
    return tk.Button(
        cha, text=chu, bg=mau_nen, fg=BG_O_NHAP, activebackground=mau_nhan,
        activeforeground=BG_O_NHAP, font=("Segoe UI", 9, "bold"),
        relief="flat", bd=0, pady=5, width=10, cursor="hand2", command=lenh,
    )

# Cửa sổ chính giữ nguyên kích thước khung 720x520
root = tk.Tk()
root.title("Quản Lý Chi Tiêu Cá Nhân - Đồ Án Python")
root.geometry("720x520")
root.resizable(False, False)
root.configure(bg=BG_NEN)

# Cấu hình theme 'clam' vì theme mặc định của Windows khóa màu nền tiêu đề bảng
style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background=BG_O_NHAP, fieldbackground=BG_O_NHAP, foreground=MAU_CHU,
                rowheight=26, borderwidth=0, font=("Segoe UI", 10))
style.configure("Treeview.Heading", background=BG_HEADER, foreground=MAU_CHU,
                font=("Segoe UI", 10, "bold"), relief="flat", padding=(6, 6))
style.map("Treeview.Heading", background=[("active", "#DFC6B0")])
style.map("Treeview", background=[("selected", BG_CHON)], foreground=[("selected", MAU_CHU)])
style.configure("TCombobox", fieldbackground=BG_O_NHAP, background=BG_HEADER,
                foreground=MAU_CHU, arrowcolor=MAU_TIEU_DE, bordercolor=VIEN_NHAT, padding=3)
style.map("TCombobox", fieldbackground=[("readonly", BG_O_NHAP)],
          selectbackground=[("readonly", BG_CHON)], selectforeground=[("readonly", MAU_CHU)])
style.configure("Vertical.TScrollbar", background=BG_HEADER, troughcolor=BG_NEN, bordercolor=VIEN_NHAT, arrowcolor=MAU_CHU)

# Tiêu đề ứng dụng
tk.Label(root, text="ỨNG DỤNG QUẢN LÝ CHI TIÊU", font=("Segoe UI", 16, "bold"), bg=BG_NEN, fg=MAU_TIEU_DE).pack(pady=(12, 8))

# Khung nhập liệu thông tin khoản chi
frame_input = tk.LabelFrame(root, text=" Thông tin khoản chi ", font=("Segoe UI", 10, "bold"),
                            bg=BG_KHUNG, fg=MAU_TIEU_DE, padx=14, pady=8, bd=1, relief="groove")
frame_input.pack(fill="x", padx=20)
frame_input.columnconfigure((1, 3), weight=1)  # Giãn đều 2 cột ô nhập cho cân đối khung

tk.Label(frame_input, text="Tên khoản chi:", font=("Segoe UI", 10), bg=BG_KHUNG, fg=MAU_CHU).grid(row=0, column=0, sticky="w", pady=5)
entry_ten = tao_o_nhap(frame_input, 28)
entry_ten.grid(row=0, column=1, padx=(8, 16), pady=5, ipady=2, sticky="ew")

tk.Label(frame_input, text="Số tiền (VNĐ):", font=("Segoe UI", 10), bg=BG_KHUNG, fg=MAU_CHU).grid(row=0, column=2, sticky="w", pady=5)
entry_tien = tao_o_nhap(frame_input, 22)
entry_tien.grid(row=0, column=3, padx=(8, 4), pady=5, ipady=2, sticky="ew")

tk.Label(frame_input, text="Danh mục:", font=("Segoe UI", 10), bg=BG_KHUNG, fg=MAU_CHU).grid(row=1, column=0, sticky="w", pady=5)
combo_danh_muc = ttk.Combobox(frame_input, values=["Ăn uống", "Đi lại", "Học tập", "Giải trí", "Khác"],
                              width=26, font=("Segoe UI", 10), state="readonly")
combo_danh_muc.current(0)
combo_danh_muc.grid(row=1, column=1, padx=(8, 16), pady=5, sticky="ew")

tk.Label(frame_input, text="Ngày chi:", font=("Segoe UI", 10), bg=BG_KHUNG, fg=MAU_CHU).grid(row=1, column=2, sticky="w", pady=5)
entry_ngay = tao_o_nhap(frame_input, 22)
entry_ngay.insert(0, datetime.now().strftime("%d/%m/%Y"))
entry_ngay.grid(row=1, column=3, padx=(8, 4), pady=5, ipady=2, sticky="ew")

# Khung nút thao tác bên trái (xanh rêu, hổ phách, đỏ gạch, latte) và ô tìm kiếm bên phải
frame_btn = tk.Frame(root, bg=BG_NEN)
frame_btn.pack(fill="x", padx=20, pady=10)

tao_nut(frame_btn, "Thêm mới", "#4F7D58", "#416849", them_khoan_chi).pack(side="left", padx=(0, 6))
tao_nut(frame_btn, "Cập nhật", "#B86A24", "#9C581D", sua_khoan_chi).pack(side="left", padx=6)
tao_nut(frame_btn, "Xóa", "#B84E3E", "#9B4032", xoa_khoan_chi).pack(side="left", padx=6)
tao_nut(frame_btn, "Làm mới", "#826F5C", "#6D5C4B", lam_moi_form).pack(side="left", padx=6)

tao_nut(frame_btn, "Tìm kiếm", "#9F5934", "#854828", lambda: tai_du_lieu(entry_tim.get().strip())).pack(side="right")
entry_tim = tao_o_nhap(frame_btn, 19)
entry_tim.pack(side="right", padx=(0, 6), ipady=3)
entry_tim.bind("<Return>", lambda e: tai_du_lieu(entry_tim.get().strip()))  # Nhấn Enter để tìm nhanh

# Đặt nhãn tổng chi tiêu neo ở đáy cửa sổ trước để không bị bảng dữ liệu đè mất chỗ
lbl_tong = tk.Label(root, text="Tổng chi tiêu: 0 VNĐ", font=("Segoe UI", 12, "bold"), bg=BG_NEN, fg=MAU_TONG)
lbl_tong.pack(side="bottom", anchor="e", padx=24, pady=(8, 12))

# Khung bảng hiển thị dữ liệu (kèm viền nâu mảnh và thanh cuộn dọc)
frame_table = tk.Frame(root, bg=VIEN_NHAT, padx=1, pady=1)
frame_table.pack(padx=20, fill="both", expand=True)

tree = ttk.Treeview(frame_table, columns=("id", "ten", "so_tien", "danh_muc", "ngay"), show="headings", height=8)
for col, text, w, anc in [
    ("id", "ID", 45, "center"), ("ten", "Tên khoản chi", 230, "w"),
    ("so_tien", "Số tiền (VNĐ)", 130, "e"), ("danh_muc", "Danh mục", 130, "center"), ("ngay", "Ngày chi", 120, "center"),
]:
    tree.heading(col, text=text)
    tree.column(col, width=w, anchor=anc)
tree.tag_configure("chan", background=BG_O_NHAP)
tree.tag_configure("le", background=BG_XEN_KE)

scroll_y = ttk.Scrollbar(frame_table, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scroll_y.set)
tree.pack(side="left", fill="both", expand=True)
scroll_y.pack(side="right", fill="y")
tree.bind("<<TreeviewSelect>>", chon_dong)  # Bắt sự kiện click dòng để đổ ngược lên form

# Khởi tạo cơ sở dữ liệu, nạp dữ liệu ban đầu và chạy vòng lặp giao diện
khoi_tao_db()
tai_du_lieu()
root.mainloop()
