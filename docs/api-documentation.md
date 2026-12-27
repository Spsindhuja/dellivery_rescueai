# Dellivery RescueAI API Documentation

## Base URL
- Development: `http://localhost:8000/api`
- Production: `https://api.dellivery-rescueai.com/api`

## Authentication
All API endpoints require authentication via Bearer token in the Authorization header:
```
Authorization: Bearer <your_tms_api_key>
```

## Error Responses
Standard error response format:
```json
{
  "error": "Error message description",
  "status_code": 400
}
```

## Endpoints

### 1. Health Check
**GET** `/health`
- **Response**: `{"status": "healthy", "service": "rescueai-backend"}`

### 2. Evaluation: Start Conversation
**POST** `/api/eval/conversations`
- **Request**:
  ```json
  {
    "awb": "AWB123",
    "tms_api_key": "YOUR_KEY"
  }
  ```
- **Response**:
  ```json
  {
    "conversation_id": "conversation_123",
    "messages": [
      {
        "text": "Hello! We attempted to deliver your order..."
      }
    ]
  }
  ```
- **Description**:
  - Reads the actual NDR from the TMS using the supplied API key
  - Identifies the shipment failure reason
  - Creates the correct conversation
  - Returns the conversation ID
  - Returns the initial agent messages

### 3. Evaluation: Process Message
**POST** `/api/eval/conversations/{id}/messages`
- **Request**:
  ```json
  {
    "text": "Tomorrow evening please"
  }
  ```
- **Response**:
  ```json
  {
    "messages": [
      {
        "text": "Your delivery has been scheduled..."
      }
    ]
  }
  ```
- **Description**:
  - Receive the customer message
  - Process it through the agent
  - Validate the intended outcome
  - Perform TMS write-back when appropriate
  - Wait for the operation to finish
  - Return the agent replies

### 4. Conversation: Start
**POST** `/api/conversations/start`
- **Request**:
  ```json
  {
    "awb": "AWB123",
    "tms_api_key": "YOUR_KEY"
  }
  ```
- **Response**:
  ```json
  {
    "conversation_id": "conversation_123",
    "messages": [...],
    "conversation_state": {...},
    "awb": "AWB123",
    "ndr_reason": "customer_unreachable",
    "detected_language": "english",
    "initial_agent_message": "Hello! We attempted to deliver your order..."
  }
  ```

### 5. Conversation: Process Message
**POST** `/api/conversations/{conversation_id}/message`
- **Request**:
  ```json
  {
    "text": "Tomorrow evening please"
  }
  ```
- **Response**:
  ```json
  {
    "conversation_id": "conversation_123",
    "messages": [...],
    "detected_intent": "reattempt_request",
    "detected_language": "english",
    "replies": [...]
  }
  ```

### 6. Operations: KPI Metrics
**GET** `/api/operations/kpi-metrics`
- **Response**: `KPIMetrics` object with all dashboard KPI values

### 7. Operations: Shipments List
**GET** `/api/operations/shipments`
- **Query Parameters**:
  - `ndr_reason`: Filter by NDR reason
  - `language`: Filter by language
  - `status`: Filter by status
  - `date_from`: Filter from date (YYYY-MM-DD)
  - `date_to`: Filter to date (YYYY-MM-DD)
  - `search_awb`: Search by AWB number
- **Response**: List of `ShipmentSummary` objects

### 8. Operations: Shipment Detail
**GET** `/api/operations/shipments/{awb}`
- **Response**: `ShipmentSummary` for the given AWB

### 9. Human Takeover
**POST** `/api/operations/shipments/{awb}/takeover`
- **Request**:
  ```json
  {
    "manual_message": "I'll take over this conversation."
  }
  ```
- **Response**: Takeover confirmation

### 10. Resume AI
**POST** `/api/operations/shipments/{awb}/resume-ai`
- **Response**: AI resume confirmation

### 11. STOP
**POST** `/api/operations/shipments/{awb}/stop`
- **Response**: STOP confirmation - suppresses further automated messages

### 12. RTO Confirm
**POST** `/api/operations/shipments/{awb}/rto-confirm`
- **Request**:
  ```json
  {
    "tms_api_key": "YOUR_KEY"
  }
  ```
- **Response**: RTO confirmation result

### 13. Update Address
**POST** `/api/operations/shipments/{awb}/update-address`
- **Request**:
  ```json
  {
    "corrected_address": "123 Main Street, Apt 4B",
    "pincode": "110001"
  }
  ```
- **Response**: Address update result