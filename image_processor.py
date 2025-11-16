from PIL import Image, ImageDraw, ImageFont
import os
import re

def parse_text_with_colors(text):
    """
    Phân tích text và tách phần text có màu đỏ (trong dấu ngoặc kép)
    Returns: list of tuples (text_segment, color)
    """
    segments = []
    pattern = r'"([^"]*)"'
    last_end = 0
    
    for match in re.finditer(pattern, text):
        # Text trước dấu ngoặc kép (màu đen)
        if match.start() > last_end:
            before_text = text[last_end:match.start()]
            # Chỉ thêm nếu không phải toàn khoảng trắng
            if before_text.strip():
                segments.append((before_text, '#000000'))
        
        # Text trong dấu ngoặc kép (màu đỏ) - loại bỏ khoảng trắng thừa
        red_text = match.group(1).strip()
        if red_text:
            segments.append((red_text, '#e83c45'))
        
        last_end = match.end()
    
    # Text còn lại sau dấu ngoặc kép cuối cùng
    if last_end < len(text):
        after_text = text[last_end:]
        if after_text.strip():
            segments.append((after_text, '#000000'))
    
    return segments

def hex_to_rgb(hex_color):
    """Chuyển đổi mã hex sang RGB"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def crop_center_with_ratio(image, target_ratio):
    """
    Crop hình theo tỷ lệ với kích thước lớn nhất có thể từ trung tâm
    target_ratio: tuple (width_ratio, height_ratio) ví dụ (1, 1) hoặc (4, 3)
    """
    width, height = image.size
    ratio_w, ratio_h = target_ratio
    
    # Tính toán kích thước crop lớn nhất theo tỷ lệ
    target_aspect = ratio_w / ratio_h
    current_aspect = width / height
    
    if current_aspect > target_aspect:
        # Hình rộng hơn, crop chiều rộng
        crop_height = height
        crop_width = int(height * target_aspect)
    else:
        # Hình cao hơn, crop chiều cao
        crop_width = width
        crop_height = int(width / target_aspect)
    
    # Crop từ trung tâm
    left = (width - crop_width) // 2
    top = (height - crop_height) // 2
    right = left + crop_width
    bottom = top + crop_height
    
    return image.crop((left, top, right, bottom))

def get_optimal_font_size(draw, text, font_path, max_width, max_height, segments, line_spacing=0.4):
    """Tìm cỡ chữ tối ưu để text vừa khung - tối ưu hóa để tìm size lớn nhất (min 70px)"""
    min_size = 30  # Kích thước tối thiểu
    max_size = 200  # Kích thước tối đa
    best_size = min_size
    
    while min_size <= max_size:
        font_size = (min_size + max_size) // 2
        font = ImageFont.truetype(font_path, font_size)
        
        # Tính chiều cao dòng
        bbox = font.getbbox('Ay')
        line_height = bbox[3] - bbox[1]
        
        # Chia text thành các dòng
        lines = wrap_text_with_colors(segments, font, max_width, draw)
        
        # Tính tổng chiều cao với line spacing
        total_height = calculate_total_height(lines, line_height, line_spacing)
        
        # Kiểm tra xem text có vừa không
        if total_height <= max_height:
            best_size = font_size
            min_size = font_size + 1
        else:
            max_size = font_size - 1
    
    return best_size

def calculate_total_height(lines, line_height, line_spacing=0.4):
    """Tính tổng chiều cao của text với line spacing"""
    if len(lines) == 0:
        return 0
    
    # Chiều cao = (số dòng × line_height) + ((số dòng - 1) × spacing)
    spacing = line_height * line_spacing
    total_height = len(lines) * line_height + (len(lines) - 1) * spacing
    
    return total_height

def wrap_text_with_colors(segments, font, max_width, draw):
    """Chia text thành nhiều dòng với xử lý màu sắc"""
    lines = []
    current_line = []
    current_width = 0
    
    for text_segment, color in segments:
        # Loại bỏ khoảng trắng đầu/cuối và split thành words
        words = text_segment.strip().split()
        
        for word in words:
            # Thêm khoảng trắng trước word (trừ word đầu tiên của dòng)
            if current_width == 0:
                test_word = word
            else:
                test_word = ' ' + word
            
            word_bbox = draw.textbbox((0, 0), test_word, font=font)
            word_width = word_bbox[2] - word_bbox[0]
            
            if current_width + word_width <= max_width:
                current_line.append((test_word, color))
                current_width += word_width
            else:
                if current_line:
                    lines.append(current_line)
                current_line = [(word, color)]
                word_bbox = draw.textbbox((0, 0), word, font=font)
                current_width = word_bbox[2] - word_bbox[0]
    
    if current_line:
        lines.append(current_line)
    
    return lines

def draw_text_with_colors(draw, lines, font, start_x, start_y, line_height, max_width, line_spacing=0.4):
    """Vẽ text với màu sắc khác nhau, justify alignment và line spacing"""
    y = start_y
    spacing = line_height * line_spacing
    
    for line_idx, line in enumerate(lines):
        # Tính tổng chiều rộng của dòng hiện tại
        line_width = 0
        for text_segment, color in line:
            bbox = draw.textbbox((0, 0), text_segment, font=font)
            line_width += bbox[2] - bbox[0]
        
        # Kiểm tra nếu là dòng cuối hoặc dòng quá ngắn thì left align
        is_last_line = (line_idx == len(lines) - 1)
        line_fill_ratio = line_width / max_width
        
        if is_last_line or line_fill_ratio < 0.75:
            # Left align cho dòng cuối hoặc dòng ngắn
            x = start_x
            for text_segment, color in line:
                rgb_color = hex_to_rgb(color)
                draw.text((x, y), text_segment, font=font, fill=rgb_color)
                bbox = draw.textbbox((x, y), text_segment, font=font)
                x = bbox[2]
        else:
            # Justify alignment cho các dòng khác
            # Tính số khoảng trắng cần thêm
            num_spaces = len(line) - 1  # Số khoảng cách giữa các từ
            
            if num_spaces > 0:
                extra_space = (max_width - line_width) / num_spaces
            else:
                extra_space = 0
            
            x = start_x
            for segment_idx, (text_segment, color) in enumerate(line):
                rgb_color = hex_to_rgb(color)
                draw.text((x, y), text_segment, font=font, fill=rgb_color)
                bbox = draw.textbbox((x, y), text_segment, font=font)
                segment_width = bbox[2] - bbox[0]
                x += segment_width
                
                # Thêm khoảng cách justify (trừ segment cuối cùng)
                if segment_idx < len(line) - 1:
                    x += extra_space
        
        # Thêm line spacing cho các dòng tiếp theo
        y += line_height + spacing

def process_image(input_path, output_path, frame_image_path, text, font_path, line_spacing=0.4):
    """
    Xử lý hình ảnh chính với layer structure mới
    """
    print(f"\n{'='*60}")
    print(f"🖼️  BẮT ĐẦU XỬ LÝ: {os.path.basename(input_path)}")
    print(f"{'='*60}")
    
    # Mở hình ảnh gốc
    print("📂 Đang mở hình ảnh gốc...")
    original_image = Image.open(input_path)
    original_size = original_image.size
    print(f"   ✓ Kích thước gốc: {original_size[0]}x{original_size[1]}px")
    
    # Chuyển sang RGB nếu cần
    if original_image.mode != 'RGB':
        print(f"🎨 Đang chuyển đổi từ {original_image.mode} sang RGB...")
        original_image = original_image.convert('RGB')
        print("   ✓ Chuyển đổi hoàn tất")
    
    # Xác định hình ngang hay dọc
    is_landscape = original_size[0] > original_size[1]
    
    # Tạo canvas 1200x1200
    canvas = Image.new('RGB', (1200, 1200), (255, 255, 255))
    
    if is_landscape:
        print("📐 Phát hiện hình ngang - Áp dụng xử lý đặc biệt...")
        
        # Layer 1: Crop tỷ lệ 1:1 với kích thước lớn nhất, resize về 1200x1200
        print("   📸 Layer 1: Crop tỷ lệ 1:1 (kích thước lớn nhất) và resize về 1200x1200...")
        layer1 = crop_center_with_ratio(original_image, (1, 1))
        layer1_size = layer1.size
        print(f"      - Kích thước sau crop 1:1: {layer1_size[0]}x{layer1_size[1]}px")
        layer1 = layer1.resize((1200, 1200), Image.Resampling.LANCZOS)
        canvas.paste(layer1, (0, 0))
        print("   ✓ Layer 1 hoàn tất (1200x1200)")
        
        # Layer 2: Crop tỷ lệ 4:3 với kích thước lớn nhất, resize về 1200x850
        print("   📸 Layer 2: Crop tỷ lệ 4:3 (kích thước lớn nhất) và resize về 1200x850...")
        layer2 = crop_center_with_ratio(original_image, (4, 3))
        layer2_size = layer2.size
        print(f"      - Kích thước sau crop 4:3: {layer2_size[0]}x{layer2_size[1]}px")
        layer2 = layer2.resize((1200, 850), Image.Resampling.LANCZOS)
        canvas.paste(layer2, (0, 0))  # margin top=0, left=0, right=0, bottom=350
        print("   ✓ Layer 2 hoàn tất (1200x850, đặt ở top, bottom margin=350)")
    else:
        print("📐 Hình dọc/vuông - Crop tỷ lệ 1:1 và resize về 1200x1200...")
        # Layer 1: Crop tỷ lệ 1:1 với kích thước lớn nhất, resize về 1200x1200
        layer1 = crop_center_with_ratio(original_image, (1, 1))
        layer1_size = layer1.size
        print(f"   - Kích thước sau crop 1:1: {layer1_size[0]}x{layer1_size[1]}px")
        layer1 = layer1.resize((1200, 1200), Image.Resampling.LANCZOS)
        canvas.paste(layer1, (0, 0))
        print("   ✓ Layer 1 hoàn tất (1200x1200)")
    
    # Layer 3: Thêm frame
    if frame_image_path and os.path.exists(frame_image_path):
        print(f"🖼️  Layer 3: Đang thêm frame: {os.path.basename(frame_image_path)}...")
        frame = Image.open(frame_image_path)
        frame_original_size = frame.size
        print(f"   ✓ Kích thước frame: {frame_original_size[0]}x{frame_original_size[1]}px")
        
        if frame.size != (1200, 1200):
            print(f"   🔄 Resize frame -> 1200x1200...")
            frame = frame.resize((1200, 1200), Image.Resampling.LANCZOS)
        
        # Paste frame với alpha channel nếu có
        if frame.mode == 'RGBA':
            print("   ✓ Áp dụng frame với alpha channel")
            canvas.paste(frame, (0, 0), frame)
        else:
            print("   ✓ Áp dụng frame")
            canvas.paste(frame, (0, 0))
        print("   ✓ Layer 3 (frame) hoàn tất")
    else:
        if frame_image_path:
            print(f"⚠️  Cảnh báo: Không tìm thấy frame tại {frame_image_path}")
        else:
            print("ℹ️  Không có frame image")
    
    # Layer 4: Vẽ text
    print("✏️  Layer 4: Chuẩn bị vẽ text...")
    draw = ImageDraw.Draw(canvas)
    
    # Định nghĩa textbox (margin left 70, top 890, right 70, bottom 520)
    text_left = 70
    text_top = 820
    text_right = 1200 - 70
    text_bottom = 1200 - 80
    max_width = text_right - text_left
    max_height = text_bottom - text_top
    
    print(f"   📏 Vùng text: x={text_left}, y={text_top}, width={max_width}, height={max_height}")
    print(f"   📏 Line spacing: {line_spacing} dòng")
    
    # Phân tích text với màu sắc
    print("   🎨 Phân tích text và màu sắc...")
    segments = parse_text_with_colors(text)
    
    # Đếm số segment màu đỏ
    red_segments = sum(1 for _, color in segments if color == '#e83c45')
    black_segments = len(segments) - red_segments
    print(f"   ✓ Text có {len(segments)} phần: {black_segments} đen, {red_segments} đỏ")
    
    # Tìm cỡ chữ phù hợp (tối đa hóa)
    print("   🔍 Đang tính toán cỡ chữ tối ưu (tối đa hóa với line spacing)...")
    optimal_size = get_optimal_font_size(draw, text, font_path, max_width, max_height, segments, line_spacing)
    font = ImageFont.truetype(font_path, optimal_size)
    print(f"   ✓ Cỡ chữ tối ưu: {optimal_size}px (Bold)")
    
    # Tính line height
    bbox = font.getbbox('Ay')
    line_height = bbox[3] - bbox[1]
    spacing_px = line_height * line_spacing
    
    # Chia text thành các dòng
    lines = wrap_text_with_colors(segments, font, max_width, draw)
    print(f"   ✓ Text được chia thành {len(lines)} dòng")
    
    # Tính tổng chiều cao thực tế của text với line spacing
    total_text_height = calculate_total_height(lines, line_height, line_spacing)
    
    # Tính vertical padding để căn giữa (margin_top = margin_bottom)
    vertical_padding = (max_height - total_text_height) / 2
    actual_start_y = text_top + vertical_padding
    
    print(f"   📏 Chiều cao dòng: {line_height}px")
    print(f"   📏 Khoảng cách giữa dòng: {spacing_px:.1f}px")
    print(f"   📏 Chiều cao text (tổng): {total_text_height:.1f}px")
    print(f"   📏 Margin top/bottom: {vertical_padding:.1f}px")
    print(f"   📏 Vị trí bắt đầu: y={actual_start_y:.1f}px")
    
    # Vẽ text lên hình
    print("   ✏️  Đang vẽ text lên hình (justify alignment, centered vertically, với line spacing)...")
    draw_text_with_colors(draw, lines, font, text_left, actual_start_y, line_height, max_width, line_spacing)
    print("   ✓ Layer 4 (text) hoàn tất")
    
    # Lưu hình với DPI 300
    print(f"💾 Đang lưu hình...")
    print(f"   - Định dạng: JPEG")
    print(f"   - Kích thước: 1200x1200px")
    print(f"   - DPI: 300")
    print(f"   - Đường dẫn: {output_path}")
    canvas.save(output_path, 'JPEG', quality=95, dpi=(300, 300))
    
    file_size = os.path.getsize(output_path) / 1024  # KB
    print(f"   ✓ Lưu thành công! Kích thước file: {file_size:.2f}KB")
    print(f"{'='*60}")
    print(f"✅ HOÀN TẤT: {os.path.basename(output_path)}")
    print(f"{'='*60}\n")

def main():
    # Cấu hình đường dẫn
    input_folder = 'input-img'
    output_folder = 'output-img'
    frame_image = 'images/phimfact-frame.png'
    font_path = 'fonts/OpenSans-Bold.ttf'  # Sử dụng font Bold
    
    # Line spacing (0.4 dòng)
    line_spacing = 0.4
    
    # Text cần thêm (ví dụ)
    text_to_add = 'Đây là text thường và đây là "text màu đỏ" tiếp tục text thường Đây là text thường và đây là "text màu đỏ" tiếp tục text thường Đây là text thường và đây là "text màu đỏ" tiếp tục text thường Đây là text thường và đây là "text màu đỏ" tiếp tục text thường'
    
    print("\n" + "="*60)
    print("🚀 BẮT ĐẦU XỬ LÝ HÀNG LOẠT HÌNH ẢNH")
    print("="*60)
    print(f"📁 Thư mục input: {input_folder}")
    print(f"📁 Thư mục output: {output_folder}")
    print(f"🖼️  Frame: {frame_image}")
    print(f"🔤 Font: {font_path}")
    print(f"📏 Line spacing: {line_spacing} dòng")
    print(f"📝 Text: {text_to_add[:50]}..." if len(text_to_add) > 50 else f"📝 Text: {text_to_add}")
    print("="*60 + "\n")
    
    # Kiểm tra font có tồn tại không
    if not os.path.exists(font_path):
        print(f"❌ LỖI: Không tìm thấy font tại {font_path}")
        return
    else:
        print(f"✓ Font tìm thấy: {font_path}\n")
    
    # Tạo thư mục output nếu chưa có
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        print(f"✓ Đã tạo thư mục output: {output_folder}\n")
    
    # Xử lý tất cả hình trong thư mục input
    supported_formats = ['.jpg', '.jpeg', '.png']
    
    # Đếm số file
    all_files = os.listdir(input_folder)
    image_files = [f for f in all_files if os.path.splitext(f)[1].lower() in supported_formats]
    
    if not image_files:
        print(f"⚠️  Không tìm thấy hình ảnh nào trong {input_folder}")
        return
    
    print(f"📊 Tìm thấy {len(image_files)} hình ảnh cần xử lý\n")
    
    success_count = 0
    error_count = 0
    
    for idx, filename in enumerate(image_files, 1):
        file_ext = os.path.splitext(filename)[1].lower()
        
        print(f"[{idx}/{len(image_files)}] Đang xử lý: {filename}")
        
        input_path = os.path.join(input_folder, filename)
        output_filename = os.path.splitext(filename)[0] + '_processed.jpg'
        output_path = os.path.join(output_folder, output_filename)
        
        try:
            process_image(input_path, output_path, frame_image, text_to_add, font_path, line_spacing)
            success_count += 1
        except Exception as e:
            error_count += 1
            print(f"\n❌ LỖI khi xử lý {filename}:")
            print(f"   {str(e)}\n")
    
    # Tổng kết
    print("\n" + "="*60)
    print("📊 KẾT QUẢ XỬ LÝ")
    print("="*60)
    print(f"✅ Thành công: {success_count}/{len(image_files)}")
    print(f"❌ Thất bại: {error_count}/{len(image_files)}")
    print(f"📁 Hình đã xử lý được lưu tại: {output_folder}")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()