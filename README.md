# Product Search Demo

Demo này triển khai một pipeline tìm kiếm sản phẩm gồm:

1. Vector database lưu mô tả sản phẩm kèm payload.
2. Semantic search dựa trên độ tương đồng vector.
3. Router LangChain chọn giữa `semantic_search` và `text2sql`.
4. Lớp tổng hợp kết quả trả lời ở đầu ra.

Repository được xây dựng bằng Python và không sử dụng Node.js.

## Features

- Lưu catalog sản phẩm mẫu trong `SQLite`.
- Xây dựng vector database từ tên, tags, category, brand và mô tả sản phẩm.
- Hỗ trợ truy vấn semantic search cho các câu hỏi thiên về nhu cầu sử dụng.
- Hỗ trợ text-to-SQL cho các câu hỏi thiên về lọc, thống kê, đếm, so sánh giá.
- Tự động định tuyến truy vấn bằng LangChain.
- Hỗ trợ hai chế độ vận hành:
  - Offline fallback, không cần API key.
  - Dùng LLM thật thông qua `OPENAI_API_KEY`.

## Tech Stack

- Python 3.11+
- LangChain
- SQLite
- NumPy
- Pydantic

## Repository Structure

```text
week12.5/
├─ data/
│  ├─ products.json
│  ├─ catalog.db
│  └─ vector.db
├─ src/
│  ├─ catalog_db.py
│  ├─ config.py
│  ├─ data_loader.py
│  ├─ embeddings.py
│  ├─ llm_support.py
│  ├─ schemas.py
│  ├─ search_service.py
│  └─ vector_db.py
├─ main.py
├─ requirements.txt
└─ README.md
```

## Python Dependencies

Repository này là Python project, vì vậy dependencies được khai báo trong `requirements.txt`.

- `requirements.txt`: danh sách package Python cần cài.
- `package.json`: không sử dụng trong repository này vì đây không phải project Node.js.

## Prerequisites

Cần cài sẵn:

- Python 3.11 hoặc mới hơn
- `pip`

Kiểm tra môi trường:

### Windows

```powershell
py --version
```

hoặc:

```powershell
python --version
```

### macOS / Linux

```bash
python3 --version
```

## Setup

### 1. Tạo virtual environment

#### Windows

```powershell
py -m venv .venv
```

Kích hoạt:

```powershell
.venv\Scripts\activate
```

Nếu không có `py`:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

#### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Cài dependencies

```bash
pip install -r requirements.txt
```

Nếu cần:

#### Windows

```powershell
py -m pip install -r requirements.txt
```

#### macOS / Linux

```bash
python3 -m pip install -r requirements.txt
```

## Build Data

Lệnh dưới đây tạo hai database:

- `data/catalog.db`
- `data/vector.db`

### Windows

```powershell
py main.py build
```

hoặc:

```powershell
python main.py build
```

### macOS / Linux

```bash
python3 main.py build
```

## Run Demo

Lệnh demo chạy một tập truy vấn mẫu để kiểm tra:

- semantic search
- text-to-SQL
- quyết định chọn tool của LangChain
- nội dung kết quả trả về

### Windows

```powershell
py main.py demo
```

hoặc:

```powershell
python main.py demo
```

### macOS / Linux

```bash
python3 main.py demo
```

## Run Single Query

### Example 1: semantic search

#### Windows

```powershell
py main.py search "Tôi cần laptop mỏng nhẹ, pin lâu để lập trình"
```

#### macOS / Linux

```bash
python3 main.py search "Tôi cần laptop mỏng nhẹ, pin lâu để lập trình"
```

### Example 2: text-to-SQL

#### Windows

```powershell
py main.py search "Sản phẩm Apple nào có giá cao nhất?"
```

#### macOS / Linux

```bash
python3 main.py search "Sản phẩm Apple nào có giá cao nhất?"
```

### Example 3: aggregate query

#### Windows

```powershell
py main.py search "Có bao nhiêu laptop còn hàng với rating trên 4.5?"
```

#### macOS / Linux

```bash
python3 main.py search "Có bao nhiêu laptop còn hàng với rating trên 4.5?"
```

## OpenAI Integration

Repository vẫn chạy được ở chế độ offline fallback mà không cần API key.

Nếu cần dùng LLM thật cho:

- router
- SQL planner
- answer summarization

thì đặt biến môi trường `OPENAI_API_KEY`.

### Windows PowerShell

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
py main.py demo
```

### macOS / Linux

```bash
export OPENAI_API_KEY="your_api_key_here"
python3 main.py demo
```

Có thể chỉ định model:

### Windows PowerShell

```powershell
$env:OPENAI_MODEL="gpt-4.1-mini"
py main.py demo
```

### macOS / Linux

```bash
export OPENAI_MODEL="gpt-4.1-mini"
python3 main.py demo
```

## Expected Behavior

Các truy vấn mô tả nhu cầu, ngữ cảnh sử dụng, hoặc mong muốn mơ hồ thường được route vào `semantic_search`.

Ví dụ:

- `"Tôi cần laptop mỏng nhẹ, pin lâu để làm việc"`
- `"Điện thoại nào chụp ảnh tốt và pin lớn?"`

Các truy vấn có cấu trúc, yêu cầu lọc, đếm, thống kê hoặc so sánh thường được route vào `text2sql`.

Ví dụ:

- `"Sản phẩm Apple nào có giá cao nhất?"`
- `"Giá trung bình của từng danh mục là bao nhiêu?"`
- `"Có bao nhiêu laptop còn hàng với rating trên 4.5?"`

## Module Overview

- `data/products.json`: dữ liệu sản phẩm mẫu.
- `src/embeddings.py`: embedding offline bằng hashing trick.
- `src/vector_db.py`: SQLite-backed vector store.
- `src/catalog_db.py`: SQLite catalog cho truy vấn SQL.
- `src/search_service.py`: service chính, quản lý routing và tool invocation.
- `src/llm_support.py`: tích hợp LLM thật hoặc fallback offline.
- `main.py`: CLI entrypoint.

## Troubleshooting

### `py` hoặc `python` không tồn tại

Cần cài Python và đảm bảo lệnh Python có trong `PATH`.

### `pip install -r requirements.txt` thất bại

Kiểm tra:

- phiên bản Python
- kết nối mạng
- quyền cài package

Có thể thử:

```bash
python -m pip install -r requirements.txt
```

hoặc:

```bash
python3 -m pip install -r requirements.txt
```

### Database chưa được tạo

Chạy lại:

```bash
python main.py build
```

hoặc trên Windows:

```powershell
py main.py build
```

### Không có `OPENAI_API_KEY`

Repository vẫn hoạt động bằng chế độ offline fallback.

## Quick Start

### Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py main.py build
py main.py demo
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py build
python3 main.py demo
```
