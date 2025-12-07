# PyTrends API for n8n

A production-ready FastAPI service that provides a REST interface for Google Trends data, designed to be easily consumed by n8n workflows.

## Features

- 🚀 **FastAPI based**: High performance, easy to extend.
- 🔍 **Google Trends Data**: Fetches "Top" and "Rising" related queries.
- 🛡️ **Production Ready**: Includes rate limiting, CORS, and API Key authentication.
- ⚙️ **Configurable**: Environment-based configuration.
- 🐳 **Deployment Ready**: Configurations for PM2, Systemd, and Nginx.

## Quick Start

### 1. Installation

```bash
# Clone the repository (if applicable) or create directory
cd trends

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Copy the example environment file:
```bash
cp env.example .env
```
Edit `.env` to set your preferences (API Key, defaults, etc.).

### 3. Run Locally

```bash
uvicorn app:app --reload
```
The API will be available at `http://localhost:8000`.
Health check: `http://localhost:8000/health`

## API Documentation

### POST /api/trends

Fetches trend data for a specific keyword.

**Request Body:**

```json
{
  "keyword": "AI",
  "timeframe": "now 7-d",
  "geo": "US",
  "hl": "en-US"
}
```

| Field | Type | Required | Description | Default |
|-------|------|----------|-------------|---------|
| `keyword` | string | Yes | The topic to search for | - |
| `timeframe` | string | No | Time range (e.g., 'now 1-d', 'today 12-m') | "now 7-d" |
| `geo` | string | No | Location code (e.g., 'US', 'GB') | "US" |
| `hl` | string | No | Language code | "en-US" |

**Response:**

```json
{
  "keyword": "AI",
  "timeframe": "now 7-d",
  "geo": "US",
  "top_queries": [
    {"query": "generative ai", "value": 100},
    {"query": "ai art", "value": 85}
  ],
  "rising_queries": [
    {"query": "chatgpt 4", "value": 5000},
    {"query": "gemini", "value": 250}
  ],
  "timestamp": "2023-12-07T12:00:00.000000"
}
```

## n8n Integration

To use this in n8n, use the **HTTP Request** node:

1. **Method**: `POST`
2. **URL**: `http://your-server-ip:8000/api/trends`
3. **Authentication**: 
   - If `API_KEY` is set in `.env`, add a Header:
     - Name: `X-API-Key`
     - Value: `your-secret-api-key`
4. **Body Parameters**:
   ```json
   {
     "keyword": "{{ $json.topic }}",
     "geo": "US"
   }
   ```

## Deployment

### Option 1: Systemd (Recommended for VPS)

1. Edit `deployment/trends-api.service` to match your paths and user.
2. Copy to systemd directory:
   ```bash
   sudo cp deployment/trends-api.service /etc/systemd/system/
   ```
3. Enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable trends-api
   sudo systemctl start trends-api
   ```

### Option 2: PM2

1. Install PM2: `npm install -g pm2`
2. Start the app:
   ```bash
   pm2 start deployment/ecosystem.config.js
   ```
3. Save configuration: `pm2 save && pm2 startup`

### Nginx Reverse Proxy

1. Install Nginx: `sudo apt install nginx`
2. Copy config: `sudo cp deployment/nginx.conf /etc/nginx/sites-available/trends-api`
3. Enable site: `sudo ln -s /etc/nginx/sites-available/trends-api /etc/nginx/sites-enabled/`
4. Test and reload: `sudo nginx -t && sudo systemctl reload nginx`

## Troubleshooting

- **429 Too Many Requests**: Google Trends API has strict rate limits. If you hit this, wait a few minutes or use proxies (not currently implemented but supported by `pytrends` via `requests_args`).
- **No data returned**: Check if the keyword is too niche or if the timeframe/geo combination has no data.

