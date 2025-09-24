# Cryptocurrency Data Processing Application API Documentation

This document provides detailed information about the RESTful API endpoints for the Cryptocurrency Data Processing Application.

## Base URL

All API endpoints are relative to the base URL:

```
http://localhost:5000/api
```

## Authentication

Currently, the API does not require authentication. In a production environment, you should implement appropriate authentication mechanisms.

## Response Format

All API responses follow a consistent JSON format:

```json
{
  "status": "success|error",
  "data": {},
  "error": {
    "code": "ERROR_CODE",
    "message": "Error message"
  }
}
```

- `status`: Indicates whether the request was successful
- `data`: Contains the response data (only present when status is "success")
- `error`: Contains error information (only present when status is "error")

## Error Codes

| Code | Description |
|------|-------------|
| `INVALID_REQUEST` | The request is invalid or missing required parameters |
| `INVALID_TIMESTAMP_FORMAT` | The timestamp format is invalid |
| `INTERNAL_ERROR` | An internal server error occurred |

## Endpoints

### Get Available Cryptocurrencies

Get a list of available cryptocurrencies.

**Endpoint:** `GET /coins`

**Example Request:**
```bash
curl http://localhost:5000/api/coins
```

**Example Response:**
```json
{
  "status": "success",
  "data": [
    "BTCUSD",
    "ETHUSD",
    "XRPUSD",
    "EOSUSD"
  ]
}
```

### Trigger Data Download

Trigger data download for specific cryptocurrencies or all cryptocurrencies.

**Endpoint:** `POST /download`

**Request Body:**
```json
{
  "symbol": "BTCUSD"  // Optional, if not provided downloads all
}
```

**Example Request:**
```bash
# Download all cryptocurrencies
curl -X POST http://localhost:5000/api/download

# Download specific cryptocurrency
curl -X POST -H "Content-Type: application/json" -d '{"symbol": "BTCUSD"}' http://localhost:5000/api/download
```

**Example Response:**
```json
{
  "status": "success",
  "data": {
    "success": true,
    "symbol": "BTCUSD",
    "message": "Download for BTCUSD completed"
  }
}
```

### Get Download Progress

Get the current download progress.

**Endpoint:** `GET /download/progress`

**Example Request:**
```bash
curl http://localhost:5000/api/download/progress
```

**Example Response:**
```json
{
  "status": "success",
  "data": {
    "total_symbols": 10,
    "downloaded_symbols": 5,
    "progress_percent": 50.0,
    "symbols_with_data": [
      "BTCUSD",
      "ETHUSD",
      "XRPUSD",
      "EOSUSD",
      "LTCUSD"
    ]
  }
}
```

### Get Raw Trade Data

Get raw trade data by symbol and time range.

**Endpoint:** `GET /trades`

**Query Parameters:**
- `symbol` (required): Cryptocurrency symbol
- `start_time` (required): Start timestamp in ISO format (YYYY-MM-DDTHH:MM:SS)
- `end_time` (required): End timestamp in ISO format (YYYY-MM-DDTHH:MM:SS)
- `limit` (optional): Maximum number of records to return

**Example Request:**
```bash
curl "http://localhost:5000/api/trades?symbol=BTCUSD&start_time=2023-01-01T00:00:00&end_time=2023-01-02T00:00:00&limit=100"
```

**Example Response:**
```json
{
  "status": "success",
  "data": [
    {
      "timestamp": "2023-01-01T00:00:00",
      "symbol": "BTCUSD",
      "side": "Buy",
      "size": 0.1,
      "price": 16500.0,
      "tick_direction": "PlusTick"
    },
    {
      "timestamp": "2023-01-01T00:00:05",
      "symbol": "BTCUSD",
      "side": "Sell",
      "size": 0.05,
      "price": 16500.5,
      "tick_direction": "ZeroPlusTick"
    }
  ],
  "count": 2
}
```

### Get Aggregated Data

Get aggregated minute-level data by symbol and time range.

**Endpoint:** `GET /aggregates`

**Query Parameters:**
- `symbol` (required): Cryptocurrency symbol
- `start_time` (required): Start timestamp in ISO format (YYYY-MM-DDTHH:MM:SS)
- `end_time` (required): End timestamp in ISO format (YYYY-MM-DDTHH:MM:SS)
- `limit` (optional): Maximum number of records to return

**Example Request:**
```bash
curl "http://localhost:5000/api/aggregates?symbol=BTCUSD&start_time=2023-01-01T00:00:00&end_time=2023-01-02T00:00:00&limit=1440"
```

**Example Response:**
```json
{
  "status": "success",
  "data": [
    {
      "timestamp": "2023-01-01T00:00:00",
      "symbol": "BTCUSD",
      "buy_volume": 1.5,
      "sell_volume": 1.2,
      "net_volume": 0.3
    },
    {
      "timestamp": "2023-01-01T00:01:00",
      "symbol": "BTCUSD",
      "buy_volume": 2.0,
      "sell_volume": 1.8,
      "net_volume": 0.2
    }
  ],
  "count": 2
}
```

### Get Application Statistics

Get statistics about the stored data.

**Endpoint:** `GET /statistics`

**Example Request:**
```bash
curl http://localhost:5000/api/statistics
```

**Example Response:**
```json
{
  "status": "success",
  "data": {
    "total_symbols": 5,
    "total_raw_records": 1000000,
    "total_aggregated_records": 50000,
    "earliest_timestamp": "2023-01-01T00:00:00",
    "latest_timestamp": "2023-01-31T23:59:59",
    "database_size_mb": 150.5
  }
}
```

### Get Application Settings

Get current application settings.

**Endpoint:** `GET /settings`

**Example Request:**
```bash
curl http://localhost:5000/api/settings
```

**Example Response:**
```json
{
  "status": "success",
  "data": {
    "download_threads": 10,
    "data_retention_days": 30,
    "data_dir": "/app/data"
  }
}
```

### Update Application Settings

Update application settings.

**Endpoint:** `POST /settings`

**Request Body:**
```json
{
  "download_threads": 20,
  "data_retention_days": 60
}
```

**Example Request:**
```bash
curl -X POST -H "Content-Type: application/json" -d '{"download_threads": 20, "data_retention_days": 60}' http://localhost:5000/api/settings
```

**Example Response:**
```json
{
  "status": "success",
  "data": {
    "success": true,
    "updated_settings": {
      "download_threads": 20,
      "data_retention_days": 60
    },
    "message": "Settings updated successfully"
  }
}
```

## Data Models

### Raw Trade Data

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | string | Trade timestamp in ISO format |
| `symbol` | string | Cryptocurrency symbol (e.g., 'BTCUSD') |
| `side` | string | Trade side ('Buy' or 'Sell') |
| `size` | number | Trade size |
| `price` | number | Trade price |
| `tick_direction` | string | Tick direction indicator |

### Aggregated Data

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | string | Minute timestamp in ISO format |
| `symbol` | string | Cryptocurrency symbol |
| `buy_volume` | number | Total buy volume for the minute |
| `sell_volume` | number | Total sell volume for the minute |
| `net_volume` | number | Net volume (buy_volume - sell_volume) for the minute |

## Error Handling

The API returns appropriate HTTP status codes and error messages for different scenarios:

### HTTP Status Codes

| Status Code | Description |
|-------------|-------------|
| `200 OK` | Request was successful |
| `400 Bad Request` | The request is invalid or missing required parameters |
| `500 Internal Server Error` | An internal server error occurred |

### Error Response Format

```json
{
  "status": "error",
  "error": {
    "code": "ERROR_CODE",
    "message": "Error message"
  }
}
```

## Rate Limiting

Currently, the API does not enforce rate limiting. In a production environment, you should implement appropriate rate limiting to prevent abuse.

## Examples

### Python Example

```python
import requests
import json
from datetime import datetime, timedelta

# Base URL
base_url = "http://localhost:5000/api"

# Get available cryptocurrencies
response = requests.get(f"{base_url}/coins")
symbols = response.json()['data']
print(f"Available symbols: {symbols}")

# Get raw trade data for the last 24 hours
end_time = datetime.now()
start_time = end_time - timedelta(days=1)

params = {
    'symbol': 'BTCUSD',
    'start_time': start_time.isoformat(),
    'end_time': end_time.isoformat()
}

response = requests.get(f"{base_url}/trades", params=params)
trades = response.json()['data']
print(f"Retrieved {len(trades)} raw trade records")

# Get aggregated data for the last 24 hours
response = requests.get(f"{base_url}/aggregates", params=params)
aggregates = response.json()['data']
print(f"Retrieved {len(aggregates)} aggregated records")

# Trigger data download
response = requests.post(f"{base_url}/download", json={'symbol': 'BTCUSD'})
result = response.json()['data']
print(f"Download result: {result['message']}")

# Get application statistics
response = requests.get(f"{base_url}/statistics")
stats = response.json()['data']
print(f"Database statistics: {stats}")
```

### JavaScript Example

```javascript
// Base URL
const baseUrl = 'http://localhost:5000/api';

// Get available cryptocurrencies
fetch(`${baseUrl}/coins`)
  .then(response => response.json())
  .then(data => {
    console.log('Available symbols:', data.data);
    
    // Get raw trade data for the last 24 hours
    const endTime = new Date();
    const startTime = new Date(endTime);
    startTime.setDate(startTime.getDate() - 1);
    
    const params = new URLSearchParams({
      symbol: 'BTCUSD',
      start_time: startTime.toISOString(),
      end_time: endTime.toISOString()
    });
    
    return fetch(`${baseUrl}/trades?${params}`);
  })
  .then(response => response.json())
  .then(data => {
    console.log(`Retrieved ${data.data.length} raw trade records`);
    
    // Get aggregated data for the last 24 hours
    const endTime = new Date();
    const startTime = new Date(endTime);
    startTime.setDate(startTime.getDate() - 1);
    
    const params = new URLSearchParams({
      symbol: 'BTCUSD',
      start_time: startTime.toISOString(),
      end_time: endTime.toISOString()
    });
    
    return fetch(`${baseUrl}/aggregates?${params}`);
  })
  .then(response => response.json())
  .then(data => {
    console.log(`Retrieved ${data.data.length} aggregated records`);
    
    // Trigger data download
    return fetch(`${baseUrl}/download`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ symbol: 'BTCUSD' })
    });
  })
  .then(response => response.json())
  .then(data => {
    console.log('Download result:', data.data.message);
    
    // Get application statistics
    return fetch(`${baseUrl}/statistics`);
  })
  .then(response => response.json())
  .then(data => {
    console.log('Database statistics:', data.data);
  })
  .catch(error => {
    console.error('Error:', error);
  });