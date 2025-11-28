```markdown
# 🎨 Image Processor API - Hướng dẫn sử dụng

API xử lý ảnh tự động với frame overlay và text styling. Hỗ trợ async processing và webhook callback.

---

## 📋 Mục lục
- [Cài đặt và khởi động](#cài-đặt-và-khởi-động)
- [API Endpoints](#api-endpoints)
- [Ví dụ HTTP Requests](#ví-dụ-http-requests)
- [Tích hợp n8n](#tích-hợp-n8n)
- [Troubleshooting](#troubleshooting)

---

## 🚀 Cài đặt và khởi động

### Bước 1: Chuẩn bị thư mục

```bash
project/
├── app.py
├── image_processor.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── config.json
├── input-img/          # Tạo thư mục này
├── output-img/         # Tạo thư mục này
├── images/
│   └── phimfact-frame.png
└── fonts/
    └── OpenSans-Bold.ttf
```

### Bước 2: Khởi động container

```bash
# Sử dụng Docker Compose (khuyến nghị)
docker-compose up -d

# Kiểm tra container đang chạy
docker-compose ps

# Xem logs
docker-compose logs -f
```

### Bước 3: Kiểm tra API

```bash
curl http://localhost:5000/health
```

**Kết quả:**
```json
{
  "status": "healthy",
  "service": "image-processor"
}
```

---

## 📡 API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/health` | Health check |
| GET | `/config` | Lấy config hiện tại |
| POST | `/config` | Cập nhật config |
| POST | `/process` | Xử lý ảnh (async) |
| GET | `/download/<filename>` | Download ảnh đã xử lý |
| GET | `/list` | List files trong input/output |

---

## 📨 Ví dụ HTTP Requests

### 1. Health Check

```bash
curl http://localhost:5000/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "image-processor"
}
```

---

### 2. Lấy Config hiện tại

```bash
curl http://localhost:5000/config
```

**Response:**
```json
{
  "frame_image": "images/phimfact-frame.png",
  "font_path": "fonts/OpenSans-Bold.ttf",
  "line_spacing": 0.4,
  "text_to_add": "Đây là text mặc định",
  "webhook_url": null
}
```

---

### 3. Cập nhật Config

```bash
curl -X POST http://localhost:5000/config \
  -H "Content-Type: application/json" \
  -d '{
    "frame_image": "images/phimfact-frame.png",
    "font_path": "fonts/OpenSans-Bold.ttf",
    "line_spacing": 0.5,
    "text_to_add": "Text mới với \"text màu đỏ\" ở giữa",
    "webhook_url": "https://your-n8n.com/webhook/image-done"
  }'
```

**Response:**
```json
{
  "status": "success",
  "config": {
    "frame_image": "images/phimfact-frame.png",
    "font_path": "fonts/OpenSans-Bold.ttf",
    "line_spacing": 0.5,
    "text_to_add": "Text mới với \"text màu đỏ\" ở giữa",
    "webhook_url": "https://your-n8n.com/webhook/image-done"
  }
}
```

---

### 4. Xử lý ảnh - UPLOAD FILE MỚI

#### Cách 1: Upload file với curl

```bash
curl -X POST http://localhost:5000/process \
  -F "file=@/path/to/your/image.jpg" \
  -F "text=Chào mừng đến với \"Việt Nam\" đất nước đẹp" \
  -F "webhook_url=https://webhook.site/your-unique-url"
```

#### Cách 2: Upload với custom parameters

```bash
curl -X POST http://localhost:5000/process \
  -F "file=@/path/to/image.jpg" \
  -F "text=Text \"đỏ\" nổi bật" \
  -F "line_spacing=0.3" \
  -F "frame_image=images/custom-frame.png" \
  -F "webhook_url=https://your-webhook.com/callback"
```

#### Cách 3: Upload với Python

```python
import requests

url = "http://localhost:5000/process"

files = {
    'file': open('/path/to/image.jpg', 'rb')
}

data = {
    'text': 'Đây là text với "màu đỏ" nổi bật',
    'webhook_url': 'https://your-webhook.com/callback'
}

response = requests.post(url, files=files, data=data)
print(response.json())
```

#### Cách 4: Upload với JavaScript/Node.js

```javascript
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

const form = new FormData();
form.append('file', fs.createReadStream('/path/to/image.jpg'));
form.append('text', 'Chào "Việt Nam"');
form.append('webhook_url', 'https://your-webhook.com/callback');

axios.post('http://localhost:5000/process', form, {
  headers: form.getHeaders()
})
.then(response => console.log(response.data))
.catch(error => console.error(error));
```

**Response (202 Accepted):**
```json
{
  "status": "processing",
  "input_file": "image.jpg",
  "output_file": "image_processed.jpg",
  "message": "Image processing started. Webhook will be called when done."
}
```

---

### 5. Xử lý ảnh - SỬ DỤNG FILE CÓ SẴN

#### Cách 1: Với curl

```bash
curl -X POST http://localhost:5000/process \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "existing-image.jpg",
    "text": "Text mới với \"phần đỏ\"",
    "webhook_url": "https://your-webhook.com/callback"
  }'
```

#### Cách 2: Với Python

```python
import requests

url = "http://localhost:5000/process"

payload = {
    "filename": "existing-image.jpg",
    "text": "Đây là \"text đỏ\" trong câu",
    "line_spacing": 0.4,
    "webhook_url": "https://your-webhook.com/callback"
}

response = requests.post(url, json=payload)
print(response.json())
```

**Response:**
```json
{
  "status": "processing",
  "input_file": "existing-image.jpg",
  "output_file": "existing-image_processed.jpg",
  "message": "Image processing started. Webhook will be called when done."
}
```

---

### 6. Webhook Callback (nhận từ container)

Khi xử lý xong, container sẽ gọi POST request đến `webhook_url` với payload:

**Success callback:**
```json
{
  "status": "success",
  "input_file": "image.jpg",
  "output_file": "image_processed.jpg",
  "timestamp": "2024-01-15T10:30:45.123456",
  "download_url": "/download/image_processed.jpg"
}
```

**Error callback:**
```json
{
  "status": "error",
  "input_file": "image.jpg",
  "error": "Font file not found",
  "timestamp": "2024-01-15T10:30:45.123456"
}
```

**Test webhook với webhook.site:**
1. Mở https://webhook.site
2. Copy URL duy nhất của bạn
3. Sử dụng URL đó làm `webhook_url`
4. Xem callback realtime trên website

---

### 7. Download ảnh đã xử lý

#### Với curl (save file)

```bash
curl -O http://localhost:5000/download/image_processed.jpg
```

#### Với curl (custom filename)

```bash
curl -o my-result.jpg http://localhost:5000/download/image_processed.jpg
```

#### Với wget

```bash
wget http://localhost:5000/download/image_processed.jpg
```

#### Với Python

```python
import requests

url = "http://localhost:5000/download/image_processed.jpg"
response = requests.get(url)

with open("result.jpg", "wb") as f:
    f.write(response.content)
```

#### Với JavaScript/Browser

```javascript
// Download trực tiếp trong browser
window.open('http://localhost:5000/download/image_processed.jpg', '_blank');

// Hoặc với fetch
fetch('http://localhost:5000/download/image_processed.jpg')
  .then(response => response.blob())
  .then(blob => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'result.jpg';
    a.click();
  });
```

---

### 8. List tất cả files

```bash
curl http://localhost:5000/list
```

**Response:**
```json
{
  "input_files": [
    "image1.jpg",
    "image2.png",
    "photo.jpeg"
  ],
  "output_files": [
    "image1_processed.jpg",
    "image2_processed.jpg"
  ]
}
```

---

## 🔗 Tích hợp n8n

### Workflow 1: Upload → Process → Callback

#### Node 1: Webhook Trigger
```json
{
  "method": "POST",
  "path": "upload-image",
  "responseMode": "lastNode"
}
```

#### Node 2: HTTP Request - Upload to Processor
```
Method: POST
URL: http://localhost:5000/process

Body Type: Multipart Form Data

Body Parameters:
  - Name: file
    Type: Binary Data
    Value: {{ $binary.data }}
  
  - Name: text
    Type: String
    Value: {{ $json.text }}
  
  - Name: webhook_url
    Type: String
    Value: {{ $resumeWebhookUrl }}
```

#### Node 3: Wait for Webhook
```
Resume Webhook: Wait for webhook call
```

#### Node 4: Download Result
```
Method: GET
URL: http://localhost:5000{{ $json.download_url }}
```

---

### Workflow 2: File có sẵn → Process

#### Curl command để trigger từ n8n:

```bash
# Giả sử file đã có trong input-img/
curl -X POST http://localhost:5000/process \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "my-image.jpg",
    "text": "Text từ n8n với \"text đỏ\"",
    "webhook_url": "https://your-n8n.domain.com/webhook/callback-id"
  }'
```

---

## 🎯 Use Cases thực tế

### Use Case 1: Batch Processing nhiều ảnh

```bash
#!/bin/bash

# Loop qua tất cả ảnh trong folder
for file in /path/to/images/*.jpg; do
  filename=$(basename "$file")
  
  curl -X POST http://localhost:5000/process \
    -F "file=@$file" \
    -F "text=Xử lý ảnh \"$filename\"" \
    -F "webhook_url=https://webhook.site/your-url"
  
  echo "Submitted: $filename"
  sleep 2  # Delay giữa các requests
done
```

---

### Use Case 2: Copy file vào volume và trigger

```bash
# Copy file vào input folder (volume mounted)
cp /source/image.jpg ./input-img/image.jpg

# Trigger xử lý
curl -X POST http://localhost:5000/process \
  -H "Content-Type: application/json" \
  -d '{
    "filename": "image.jpg",
    "text": "Custom text here",
    "webhook_url": "https://your-callback.com"
  }'
```

---

### Use Case 3: Dynamic text từ database

```python
import requests
import sqlite3

# Lấy data từ DB
conn = sqlite3.connect('quotes.db')
cursor = conn.execute("SELECT text FROM quotes WHERE id = 1")
quote = cursor.fetchone()[0]

# Xử lý ảnh với text từ DB
response = requests.post(
    'http://localhost:5000/process',
    files={'file': open('image.jpg', 'rb')},
    data={
        'text': quote,
        'webhook_url': 'https://callback.com'
    }
)

print(response.json())
```

---

## 🛠️ Troubleshooting

### Lỗi: Connection refused

```bash
# Kiểm tra container có chạy không
docker-compose ps

# Xem logs
docker-compose logs image-processor

# Restart container
docker-compose restart
```

---

### Lỗi: Font not found

```bash
# Kiểm tra font có trong container không
docker exec -it image-processor-api ls -la /app/fonts/

# Copy font vào container nếu thiếu
docker cp ./fonts/OpenSans-Bold.ttf image-processor-api:/app/fonts/
```

---

### Lỗi: Webhook không được gọi

1. Test webhook URL trước:
```bash
curl -X POST https://your-webhook.com/test \
  -H "Content-Type: application/json" \
  -d '{"test": "data"}'
```

2. Kiểm tra logs container:
```bash
docker-compose logs -f image-processor
```

---

### Lỗi: File too large

Tăng upload size limit trong nginx (nếu dùng):
```nginx
client_max_body_size 50M;
```

Hoặc trong Flask app.py:
```python
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB
```

---

## 🐳 Docker Commands hữu ích

```bash
# Xem logs realtime
docker-compose logs -f

# Restart service
docker-compose restart image-processor

# Stop service
docker-compose stop

# Start service
docker-compose start

# Rebuild image
docker-compose build --no-cache

# Remove all (containers + volumes)
docker-compose down -v

# Exec vào container
docker exec -it image-processor-api bash

# Copy file vào container
docker cp local-file.jpg image-processor-api:/app/input-img/

# Copy file từ container ra
docker cp image-processor-api:/app/output-img/result.jpg ./
```

---

## 📊 Testing với Postman

### Import Collection này vào Postman:

```json
{
  "info": {
    "name": "Image Processor API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "url": "http://localhost:5000/health"
      }
    },
    {
      "name": "Upload & Process",
      "request": {
        "method": "POST",
        "url": "http://localhost:5000/process",
        "body": {
          "mode": "formdata",
          "formdata": [
            {
              "key": "file",
              "type": "file",
              "src": "/path/to/image.jpg"
            },
            {
              "key": "text",
              "value": "Text với \"màu đỏ\"",
              "type": "text"
            },
            {
              "key": "webhook_url",
              "value": "https://webhook.site/your-url",
              "type": "text"
            }
          ]
        }
      }
    },
    {
      "name": "Download Result",
      "request": {
        "method": "GET",
        "url": "http://localhost:5000/download/image_processed.jpg"
      }
    }
  ]
}
```

---

## 💡 Tips

1. **Test webhook trước**: Dùng https://webhook.site để test webhook callback
2. **Monitor logs**: Luôn mở logs khi test: `docker-compose logs -f`
3. **Volume mounting**: Files trong `input-img/` và `output-img/` có thể truy cập trực tiếp từ host
4. **Async processing**: API trả về ngay, xử lý trong background
5. **Multiple requests**: API có thể xử lý nhiều requests đồng thời

---

## 📞 Support

Nếu gặp vấn đề:
1. Kiểm tra logs: `docker-compose logs -f`
2. Verify container health: `curl http://localhost:5000/health`
3. Test từng endpoint riêng lẻ
4. Kiểm tra file permissions trong volumes

---

## 📝 License

MIT License
```
