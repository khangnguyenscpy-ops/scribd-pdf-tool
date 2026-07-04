import streamlit as st
import re
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from PIL import Image

# Cấu hình giao diện web Streamlit
st.set_page_config(page_title="Scribd to PDF Fixer", page_icon="📄", layout="centered")

st.title("📄 Scribd Document Downloader & Font Fixer")
st.write("Chuyển đổi link Scribd thành file PDF sạch, tự động sửa lỗi font tiếng Việt và xóa quảng cáo.")

# Lưu trạng thái file PDF tránh bị reset khi bấm nút khác
if "pdf_file_path" not in st.session_state:
    st.session_state.pdf_file_path = None

input_url = st.text_input("Nhập liên kết Scribd của bạn:", placeholder="https://www.scribd.com/document/.../")

def convert_scribd_link(url):
    match = re.search(r'https://www\.scribd\.com/document/(\d+)/', url)
    if match:
        return f'https://www.scribd.com/embeds/{match.group(1)}/content'
    return None

if st.button("🚀 Bắt đầu xử lý và tạo PDF", type="primary"):
    if not input_url:
        st.error("Vui lòng điền link Scribd trước khi nhấn bắt đầu!")
    else:
        converted_url = convert_scribd_link(input_url)
        if not converted_url:
            st.error("Định dạng link Scribd không đúng, vui lòng kiểm tra lại.")
        else:
            status = st.empty()
            progress_bar = st.progress(0)
            
            status.info("🌐 Đang khởi động trình duyệt ảo trên máy chủ...")
            
            # Cấu hình Chrome chạy ẩn trên môi trường đám mây
            options = Options()
            options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1200,1600")
            
            try:
                driver = webdriver.Chrome(options=options)
                driver.get(converted_url)
                time.sleep(3)
                
                status.info("🛠️ Đang thực thi mã sửa lỗi font chữ và ẩn thanh công cụ thừa...")
                
                # Sửa lỗi font chữ Tiếng Việt bị lỗi ô vuông & ẩn các thanh toolbar theo logic gốc của bạn
                fix_ui_script = """
                var style = document.createElement('style');
                style.textContent = '*, text, tspan, div, span, p { font-family: Arial, Helvetica, sans-serif !important; } .toolbar_top, .toolbar_bottom, .page_blur_promo { display: none !important; }';
                document.head.appendChild(style);
                
                var elements = document.querySelectorAll('.document_scroller');
                elements.forEach(el => el.setAttribute('class', ''));
                """
                driver.execute_script(fix_ui_script)
                
                status.info("📸 Đang tự động cuộn trang và kết xuất dữ liệu...")
                page_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='page']")
                
                images = []
                total_pages = len(page_elements)
                
                if total_pages == 0:
                    status.error("Không tìm thấy nội dung trang tài liệu. Hãy chắc chắn đây là link tài liệu công khai.")
                    driver.quit()
                else:
                    for idx, page in enumerate(page_elements):
                        # Cuộn đến từng trang chính xác theo code của bạn
                        driver.execute_script("arguments[0].scrollIntoView();", page)
                        time.sleep(0.4)
                        
                        # Chụp màn hình trang đó để giữ định dạng gốc không bị lỗi chữ
                        png = page.screenshot_as_png
                        temp_img_path = f"tmp_page_{idx}.png"
                        with open(temp_img_path, "wb") as f:
                            f.write(png)
                        
                        img = Image.open(temp_img_path).convert("RGB")
                        images.append(img)
                        os.remove(temp_img_path)
                        
                        # Cập nhật thanh tiến trình lên giao diện web
                        progress_bar.progress(int((idx + 1) / total_pages * 100))
                        status.text(f"📊 Tiến trình: Đã xử lý xong trang {idx + 1}/{total_pages}")
                    
                    driver.quit()
                    
                    # Xuất danh sách ảnh thành file PDF
                    output_pdf_name = "Scribd_Fixed_Document.pdf"
                    if images:
                        images[0].save(output_pdf_name, save_all=True, append_images=images[1:])
                        st.session_state.pdf_file_path = output_pdf_name
                        status.success("✨ Đã tạo xong file PDF sạch không lỗi font!")
            
            except Exception as e:
                st.error(f"Lỗi hệ thống trong quá trình chạy trình duyệt: {str(e)}")

# Nếu tạo file thành công, hiển thị nút bấm để người dùng click tải về máy
if st.session_state.pdf_file_path and os.path.exists(st.session_state.pdf_file_path):
    with open(st.session_state.pdf_file_path, "rb") as pdf_file:
        st.download_button(
            label="📥 Tải file PDF đầy đủ về máy",
            data=pdf_file,
            file_name="Scribd_Document_Fixed.pdf",
            mime="application/pdf"
        )
