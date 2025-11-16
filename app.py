from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
import os
import json
import requests
from threading import Thread
from image_processor import process_image
import logging
from datetime import datetime

app = Flask(__name__)

# Cấu hình
UPLOAD_FOLDER = 'input-img'
OUTPUT_FOLDER = 'output-img'
CONFIG_FILE = 'config.json'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

# Tạo thư mục nếu chưa có
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Cấu hình logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_config():
    """Load config từ file config.json"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        'frame_image': 'images/phimfact-frame.png',
        'font_path': 'fonts/OpenSans-Bold.ttf',
        'line_spacing': 0.4,
        'text_to_add': 'Default text',
        'webhook_url': None
    }

def process_image_async(input_path, output_path, config, webhook_url=None):
    """Xử lý ảnh trong background thread và gọi webhook khi xong"""
    try:
        logger.info(f"Bắt đầu xử lý: {input_path}")
        
        process_image(
            input_path=input_path,
            output_path=output_path,
            frame_image_path=config.get('frame_image'),
            text=config.get('text_to_add', ''),
            font_path=config.get('font_path', 'fonts/OpenSans-Bold.ttf'),
            line_spacing=config.get('line_spacing', 0.4)
        )
        
        logger.info(f"Hoàn thành xử lý: {output_path}")
        
        # Gọi webhook nếu có
        if webhook_url:
            try:
                result_data = {
                    'status': 'success',
                    'input_file': os.path.basename(input_path),
                    'output_file': os.path.basename(output_path),
                    'timestamp': datetime.now().isoformat(),
                    'download_url': f'/download/{os.path.basename(output_path)}'
                }
                response = requests.post(webhook_url, json=result_data, timeout=10)
                logger.info(f"Đã gọi webhook: {response.status_code}")
            except Exception as e:
                logger.error(f"Lỗi khi gọi webhook: {str(e)}")
                
    except Exception as e:
        logger.error(f"Lỗi xử lý ảnh: {str(e)}")
        
        # Gọi webhook báo lỗi
        if webhook_url:
            try:
                error_data = {
                    'status': 'error',
                    'input_file': os.path.basename(input_path),
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                requests.post(webhook_url, json=error_data, timeout=10)
            except:
                pass

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'image-processor'})

@app.route('/config', methods=['GET', 'POST'])
def config():
    """GET: Lấy config hiện tại, POST: Cập nhật config"""
    if request.method == 'GET':
        return jsonify(load_config())
    
    elif request.method == 'POST':
        try:
            new_config = request.json
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, ensure_ascii=False, indent=2)
            return jsonify({'status': 'success', 'config': new_config})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/process', methods=['POST'])
def process():
    """
    Xử lý ảnh với các options:
    1. Upload file trực tiếp (multipart/form-data)
    2. Chỉ định filename đã có sẵn trong input-img
    
    Body parameters (JSON hoặc form-data):
    - text: Text cần thêm (optional, dùng từ config nếu không có)
    - frame_image: Đường dẫn frame (optional)
    - font_path: Đường dẫn font (optional)
    - line_spacing: Khoảng cách dòng (optional)
    - webhook_url: URL để callback khi xong (optional)
    - filename: Tên file đã có trong input-img (nếu không upload)
    """
    try:
        # Load config mặc định
        config = load_config()
        
        # Override config từ request
        if request.is_json:
            data = request.json
        else:
            data = request.form.to_dict()
        
        # Cập nhật config từ request
        if 'text' in data:
            config['text_to_add'] = data['text']
        if 'frame_image' in data:
            config['frame_image'] = data['frame_image']
        if 'font_path' in data:
            config['font_path'] = data['font_path']
        if 'line_spacing' in data:
            config['line_spacing'] = float(data['line_spacing'])
        
        webhook_url = data.get('webhook_url') or config.get('webhook_url')
        
        # Xử lý file input
        if 'file' in request.files:
            # Upload file mới
            file = request.files['file']
            if file.filename == '':
                return jsonify({'status': 'error', 'message': 'No file selected'}), 400
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                input_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(input_path)
                logger.info(f"File uploaded: {filename}")
            else:
                return jsonify({'status': 'error', 'message': 'Invalid file type'}), 400
                
        elif 'filename' in data:
            # Sử dụng file đã có
            filename = secure_filename(data['filename'])
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            
            if not os.path.exists(input_path):
                return jsonify({'status': 'error', 'message': f'File not found: {filename}'}), 404
        else:
            return jsonify({'status': 'error', 'message': 'No file provided'}), 400
        
        # Tạo output filename
        output_filename = os.path.splitext(filename)[0] + '_processed.jpg'
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        
        # Xử lý ảnh trong background thread
        thread = Thread(
            target=process_image_async,
            args=(input_path, output_path, config, webhook_url)
        )
        thread.start()
        
        return jsonify({
            'status': 'processing',
            'input_file': filename,
            'output_file': output_filename,
            'message': 'Image processing started. Webhook will be called when done.'
        }), 202
        
    except Exception as e:
        logger.error(f"Error in /process: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/download/<filename>', methods=['GET'])
def download(filename):
    """Download processed image"""
    try:
        filepath = os.path.join(OUTPUT_FOLDER, secure_filename(filename))
        if os.path.exists(filepath):
            return send_file(filepath, mimetype='image/jpeg', as_attachment=True)
        else:
            return jsonify({'status': 'error', 'message': 'File not found'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/list', methods=['GET'])
def list_files():
    """List files trong input và output folders"""
    try:
        input_files = os.listdir(UPLOAD_FOLDER)
        output_files = os.listdir(OUTPUT_FOLDER)
        
        return jsonify({
            'input_files': input_files,
            'output_files': output_files
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)