import streamlit as st
from supabase import create_client, Client
import datetime
import math
import time

# ==========================================
# 1. ตั้งค่าหน้าเพจ
# ==========================================
st.set_page_config(page_title="My Photo Log", page_icon="📸", layout="centered")

if "page_num" not in st.session_state:
    st.session_state.page_num = 1

# ==========================================
# 2. เมนูด้านข้าง (ตั้งค่าตำแหน่งปัจจุบันสำหรับอัปโหลด)
# ==========================================
with st.sidebar:
    st.header("📍 ตำแหน่งของคุณ")
    
    tz_options = {
        "❌ ไม่มี (แสดงแค่เวลาไทย)": "none",
        "🇺🇸 Washington D.C. (UTC-4)": -4,
        "🇬🇧 London (UTC+1)": 1,
        "🇯🇵 Tokyo (UTC+9)": 9,
        "🇦🇺 Sydney (UTC+10)": 10,
        "🌍 เลื่อนเวลาเอง (Custom)": "custom"
    }
    
    selected_tz_label = st.selectbox("เลือกเมืองปัจจุบัน", list(tz_options.keys()))
    
    if tz_options[selected_tz_label] == "none":
        second_tz_offset = None
        custom_city_name = ""
    elif tz_options[selected_tz_label] == "custom":
        second_tz_offset = st.slider("ปรับชั่วโมง (+/- จาก UTC)", -12, 14, -4)
        custom_city_name = st.text_input("ระบุชื่อเมืองที่ต้องการแสดงผล", value="New City")
    else:
        second_tz_offset = tz_options[selected_tz_label]
        default_city = selected_tz_label.split(" (")[0].split(" ", 1)[-1]
        custom_city_name = st.text_input("ระบุชื่อเมืองที่ต้องการแสดงผล", value=default_city)
    
    if custom_city_name and not custom_city_name.strip():
        custom_city_name = "Local"

# ==========================================
# 3. เชื่อมต่อ Supabase
# ==========================================
SUPABASE_URL = "https://wcumqheyetylkijojvri.supabase.co"
SUPABASE_KEY = "sb_publishable_uf0gpBmWN13Eh3-hobOSQg_hhA3GSBq"

@st.cache_resource
def init_connection():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase: Client = init_connection()

def delete_photo(photo_id, file_url):
    try:
        file_name = file_url.split("/")[-1].split("?")[0]
        storage_response = supabase.storage.from_("photo_logs").remove([file_name])
        
        if storage_response:
            supabase.table("Photo").delete().eq("id", photo_id).execute()
            st.toast(f"ลบรูปภาพและข้อมูลสำเร็จ!", icon="🗑️")
            time.sleep(1)
            st.rerun()
        else:
            st.error("ไม่สามารถลบไฟล์ใน Storage ได้")
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการลบ: {e}")

# ==========================================
# 4. ฟอร์มอัปโหลดรูปภาพ 
# ==========================================
st.title("📸 My Photo Log")

with st.form("upload_form", clear_on_submit=True):
    uploaded_files = st.file_uploader("เลือกรูปภาพ (เลือกได้หลายรูป)...", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
    
    caption_text = st.text_area("✍️ เพิ่มคำบรรยายรูปภาพ:", placeholder="บันทึกเรื่องราวที่นี่...")
    
    with st.expander("🎨 ตกแต่งข้อความแคปชัน (ตัวเลือกเพิ่มเติม)"):
        style_col1, style_col2 = st.columns(2)
        with style_col1:
            selected_color = st.color_picker("เลือกสีข้อความ", "#333333")
        with style_col2:
            font_options = {
                "มาตรฐาน (Sans-serif)": "sans-serif",
                "มีหัว (Serif)": "serif",
                "พิมพ์ดีด (Monospace)": "monospace",
                "ลายมือ (Cursive)": "cursive",
                "ตัวอักษรแฟนซี (Fantasy)": "fantasy"
            }
            selected_font_label = st.selectbox("เลือกแบบอักษร", list(font_options.keys()))
            selected_font = font_options[selected_font_label]
    
    submitted = st.form_submit_button("บันทึกรูปลงแกลลอรี")
    
    if submitted and uploaded_files:
        total_files = len(uploaded_files)
        my_bar = st.progress(0, text=f"กำลังบันทึก {total_files} รูป...")
        
        for i, file in enumerate(uploaded_files):
            timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = file.name.split('.')[-1]
            new_file_name = f"photo_{timestamp_str}_{i}.{file_ext}"
            
            supabase.storage.from_("photo_logs").upload(new_file_name, file.getvalue())
            img_url = supabase.storage.from_("photo_logs").get_public_url(new_file_name)
            
            supabase.table("Photo").insert({
                "image_url": img_url, 
                "caption": caption_text,
                "text_color": selected_color,
                "font_family": selected_font,
                "city_name": custom_city_name if second_tz_offset is not None else None,
                "tz_offset": second_tz_offset
            }).execute()
            
            my_bar.progress((i + 1) / total_files, text=f"อัปโหลดเสร็จแล้ว {i + 1}/{total_files} รูป")
            
        st.success(f"✅ บันทึกสำเร็จทั้งหมด {total_files} รูป!")
        time.sleep(1)
        st.session_state.page_num = 1
        st.rerun()
    elif submitted and not uploaded_files:
        st.warning("⚠️ กรุณาเลือกรูปภาพอย่างน้อย 1 รูปก่อนกดบันทึกครับ")

st.divider()

# ==========================================
# 5. แกลลอรี และการแสดงผลใต้ภาพ
# ==========================================
ITEMS_PER_PAGE = 25

# หากต้องการให้รูปเก่าอยู่บนสุด ให้เปลี่ยน desc=True เป็น desc=False
response = supabase.table("Photo").select("*", count="exact").order("created_at", desc=True).execute()
all_photos = response.data
total_photos = len(all_photos)
total_pages = math.ceil(total_photos / ITEMS_PER_PAGE) if total_photos > 0 else 1

if st.session_state.page_num > total_pages:
    st.session_state.page_num = total_pages

def render_pagination(position_key):
    page_col1, page_col2, page_col3 = st.columns([1, 2, 1])
    with page_col1:
        if st.session_state.page_num > 1:
            if st.button("⬅️ หน้าก่อนหน้า", use_container_width=True, key=f"prev_{position_key}"):
                st.session_state.page_num -= 1
                st.rerun()
    with page_col2:
        st.markdown(f"<div style='text-align: center; margin-top: 5px;'><b>หน้า {st.session_state.page_num} จาก {total_pages}</b></div>", unsafe_allow_html=True)
    with page_col3:
        if st.session_state.page_num < total_pages:
            if st.button("หน้าถัดไป ➡️", use_container_width=True, key=f"next_{position_key}"):
                st.session_state.page_num += 1
                st.rerun()

if total_photos > 0:
    st.subheader(f"แกลลอรี ({total_photos} รูป)")
    render_pagination("top")
    st.write("") 

    start_idx = (st.session_state.page_num - 1) * ITEMS_PER_PAGE
    end_idx = start_idx + ITEMS_PER_PAGE
    current_page_photos = all_photos[start_idx:end_idx]

    # === ส่วนแสดงผลแกลลอรี ===
    for i in range(0, len(current_page_photos), 2):
        cols = st.columns(2)
        
        # --- วาดรูปฝั่งซ้าย (รูปที่ i) ---
        with cols[0]:
            item = current_page_photos[i]
            st.image(item["image_url"], use_container_width=True)
            
            t_color = item.get('text_color') or '#333333'
            f_family = item.get('font_family') or 'sans-serif'
            item_city_name = item.get('city_name')
            item_tz_offset = item.get('tz_offset')
            
            db_time = datetime.datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
            bkk_time = db_time + datetime.timedelta(hours=7)
            
            cap = item.get('caption', '')
            # เอาแท็กชื่อออก เหลือแค่แคปชัน
            html_content = f"<div style='color: {t_color}; font-family: {f_family}; font-size: 1.1em; margin-bottom: 8px;'>{cap}</div>"
            
            time_style = "font-size: 0.75em; color: #888; text-align: right; margin-bottom: 10px; line-height: 1.2;"
            
            if item_tz_offset is not None and item_city_name is not None:
                sec_time = db_time + datetime.timedelta(hours=float(item_tz_offset))
                html_content += f"<div style='{time_style}'>🇹🇭 BKK: {bkk_time.strftime('%d %b, %H:%M')}<br>🌍 {item_city_name}: {sec_time.strftime('%d %b, %H:%M')}</div>"
            else:
                html_content += f"<div style='{time_style}'>🇹🇭 BKK: {bkk_time.strftime('%d %b, %H:%M')}</div>"
            
            st.markdown(html_content, unsafe_allow_html=True)
            
            del_key = f"confirm_del_{item['id']}"
            if st.session_state.get(del_key, False):
                st.markdown("<div style='text-align: center; color: #d32f2f; font-size: 0.9em; font-weight: bold; margin-bottom: 5px;'>⚠️ ยืนยันลบ?</div>", unsafe_allow_html=True)
                pop_col1, pop_col2 = st.columns(2)
                with pop_col1:
                    if st.button("✅", key=f"conf_{item['id']}", type="primary", use_container_width=True):
                        st.session_state[del_key] = False
                        delete_photo(item["id"], item["image_url"])
                with pop_col2:
                    if st.button("❌", key=f"cancel_{item['id']}", use_container_width=True):
                        st.session_state[del_key] = False
                        st.rerun()
            else:
                if st.button("🗑️ ลบ", key=f"del_btn_{item['id']}", use_container_width=True):
                    st.session_state[del_key] = True
                    st.rerun()
        
        # --- วาดรูปฝั่งขวา (รูปที่ i+1) ถ้ามีรูปเหลือ ---
        if i + 1 < len(current_page_photos):
            with cols[1]:
                item2 = current_page_photos[i+1]
                st.image(item2["image_url"], use_container_width=True)
                
                t_color2 = item2.get('text_color') or '#333333'
                f_family2 = item2.get('font_family') or 'sans-serif'
                item_city_name2 = item2.get('city_name')
                item_tz_offset2 = item2.get('tz_offset')
                
                db_time2 = datetime.datetime.fromisoformat(item2["created_at"].replace("Z", "+00:00"))
                bkk_time2 = db_time2 + datetime.timedelta(hours=7)
                
                cap2 = item2.get('caption', '')
                html_content2 = f"<div style='color: {t_color2}; font-family: {f_family2}; font-size: 1.1em; margin-bottom: 8px;'>{cap2}</div>"
                
                if item_tz_offset2 is not None and item_city_name2 is not None:
                    sec_time2 = db_time2 + datetime.timedelta(hours=float(item_tz_offset2))
                    html_content2 += f"<div style='{time_style}'>🇹🇭 BKK: {bkk_time2.strftime('%d %b, %H:%M')}<br>🌍 {item_city_name2}: {sec_time2.strftime('%d %b, %H:%M')}</div>"
                else:
                    html_content2 += f"<div style='{time_style}'>🇹🇭 BKK: {bkk_time2.strftime('%d %b, %H:%M')}</div>"
                
                st.markdown(html_content2, unsafe_allow_html=True)
                
                del_key2 = f"confirm_del_{item2['id']}"
                if st.session_state.get(del_key2, False):
                    st.markdown("<div style='text-align: center; color: #d32f2f; font-size: 0.9em; font-weight: bold; margin-bottom: 5px;'>⚠️ ยืนยันลบ?</div>", unsafe_allow_html=True)
                    pop_col1_2, pop_col2_2 = st.columns(2)
                    with pop_col1_2:
                        if st.button("✅", key=f"conf_{item2['id']}", type="primary", use_container_width=True):
                            st.session_state[del_key2] = False
                            delete_photo(item2["id"], item2["image_url"])
                    with pop_col2_2:
                        if st.button("❌", key=f"cancel_{item2['id']}", use_container_width=True):
                            st.session_state[del_key2] = False
                            st.rerun()
                else:
                    if st.button("🗑️ ลบ", key=f"del_btn_{item2['id']}", use_container_width=True):
                        st.session_state[del_key2] = True
                        st.rerun()

    st.divider()
    render_pagination("bottom")

else:
    st.info("ยังไม่มีรูปภาพ ลองอัปโหลดรูปแรกของคุณดูสิ!")