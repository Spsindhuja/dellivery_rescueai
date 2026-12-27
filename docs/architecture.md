# Dellivery RescueAI - Architecture Document

## Overview
A complete, production-style AI application for forward-deployed engineer assessment,
building an AI-powered system that contacts customers through a WhatsApp-style chat
interface, understands their language, resolves delivery problems, and updates the
Transport Management System (TMS).

## Technology Stack

### Backend
- **FastAPI**: Web framework for building the API
- **SQLAlchemy**: ORM for database operations
- **SQLite**: Initial database (migration path to PostgreSQL)
- **HTTPX**: Async HTTP client for TMS API
- **Pydantic**: Data validation and settings management
- **Alemic**: Database migration tool

### AI/ML
- **Gemini API**: LLM for conversation agent (structured JSON output)
- **Intent Extraction**: Rule-based + LLM-assisted intent detection
- **Language Detection**: Script-based detection (Devanagari, Tamil, Romanized Hindi)
- **Conversation State Management**: Finite state machine

### Frontend
- **React**: UI library
- **Vite**: Build tool and dev server
- **Tailwind CSS**: Styling framework
- **Recharts**: Analytics charts
- **Lucide Icons**: Icon set

### Infrastructure
- **Render**: Deployment platform
- **Environment Variables**: For secrets and configuration

## High-Level Architecture

```mermaid
graph TD
    subgraph Client
        C1[Customer Browser]
        C2[Operations Dashboard]
    end

    subgraph Backend [FastAPI Backend]
        B1[TMS Client]
        B2[Agent Orchestrator]
        B3[Conversation State Manager]
        B4[Database]
    end

    subgraph TMS [Transport Management System]
        T1[NDR Events]
        T2[Shipment Records]
        T3[Customer Data]
    end

    C1 -->|Chat Messages| B2
    C2 -->|API Calls| B1
    B1 -->|Read/Write| TMS
    B2 -->|Persist| B4
    B2 -->|Query| B4
    B4 -->|Data| B1
    B4 -->|Data| B2
```

## Component Details

### 1. TMS Integration Layer (B1)
- **HTTP Client**: HTTPX with timeout, retry, and backoff
- **Authentication**: Bearer token via POST /v1/sandbox/tenants
- **Rate Limiting**: Semaphore-based (30 req/min)
- **Pagination**: Automatic pagination handling
- **Idempotency**: Stable idempotency keys for all write operations
- **Error Handling**: Structured error types, Retry-After support

### 2. Agent Orchestrator (B2)
- **Language Detection**: Script-based detection
- **Intent Extraction**: Keyword-based + LLM validation
- **Conversation State**: Finite state machine with well-defined transitions
- **Business Rules**: Validated before any TMS operation
- **Controlled Tool Execution**: Only permitted operations executed

### 3. Conversation State Manager (B3)
- **State Machine States**: initial → language_detection → intent_extraction → 
  information_collection → business_validation → tms_operation → 
  confirmation → completed/failed/opted_out
- **Message History**: Persisted in database
- **Outcome Collection**: Structured customer outcome
- **Reminder System**: One automated reminder after no response
- **STOP Handling**: Immediate suppression on customer opt-out

### 4. Database (B4)
- **NDREventModel**: NDR events from TMS
- **ConversationModel**: Conversation state and messages
- **KMIMetricsModel**: KPI metrics snapshots
- **Indexes**: Optimized for common query patterns

### 5. Operations Dashboard (C2)
- **KPI Cards**: Total NDR, contacted, resolved, rescued, RTO %, avg time
- **Shipment Management**: AWB, customer, NDR reason, status, language, last activity, actions
- **Filters**: NDR reason, status, language, date range, AWB search
- **Conversation Interface**: Full message history, AI-detected intent, timeline
- **Human Takeover**: Take control, pause AI, send manual message, resume AI

## Data Flow

### NDR Event Processing Flow
```
TMS NDR Event
    |
    v
FastAPI Webhook/Client
    |
    v
Agent Orchestrator
    +--> Language Detection
    +--> Intent Extraction
    +--> Conversation State Check
    +--> Business Rule Validation
    v
Customer Chat Interface
    v
Structured Customer Outcome
    v
Validation & Authorization
    v
TMS API Write-back (idempotent)
    v
Database & Timeline Update
    v
Operations Dashboard Refresh
```

### Conversation Flow
```
Customer NDR Event
    |
    v
Agent: "Hello! We attempted delivery... Would you like another attempt?"
    |
    v
Customer: "Kal evening chalega."
    |
    v
Agent: Intent=reattempt_request, Extract: date="kal" (tomorrow)
    |
    v
Business Rule: Validate date is within 14 days
    |
    v
TMS Write-back: Schedule reattempt (idempotent key)
    |
    v
Agent: "Your delivery has been scheduled for tomorrow evening."
    |
    v
Customer: (or further messages)
    |
    v
... continue state machine ...
    |
    v
Final Outcome: rescued / rto_confirmed / opted_out
    |
    v
Dashboard Updated
```

## Safety and PII Protection

### PII Masking
1. **Before LLM**: All customer data (name, phone, address) masked before sending to LLM
2. **In Logs**: PII redacted in application logs (mask utility function)
3. **Fields Masked**: customer_name, customer_phone, delivery_address, pincode

### Abuse Detection
- Message pattern analysis for abusive content
- Automatic escalation after detected abuse
- Conversation termination if necessary

### STOP Handling
- Customer sends "STOP" → immediate suppression of further messages
- State transition to `opted_out`
- No further TMS operations attempted
- Audit trail maintained

### Conversation Safety
- No promises of refunds or discounts
- No unauthorized address/delivery changes
- Human escalation when needed (after max attempts or abuse)
- Safe closure of conversations

## IDempotency Strategy

### Key Generation
```
idempotency_key = f"rescueai_{md5(environment:operation:awb:timestamp)[:16]}"
```

### API Support
- TMS sandbox supports `Idempotency-Key` header
- Client stores used keys in database
- On conflict (409), check if operation already exists
- Never retry non-idempotent operations with new keys

### Example Operations
- Record NDR event → idempotency key: `rescueai_ndr_{awb}`
- Update NDR status → idempotency key: `rescueai_status_{awb}`
- Confirm RTO → idempotency key: `rescueai_rto_{awb}`

## Deployment Architecture

### Development
```
Local machine
  └─ FastAPI on port 8000
  └─ React Vite on port 5173
  └─ SQLite database
```

### Production (Render)
```
Production Environment
  └─ FastAPI service (Web Service)
      ├── Environment variables for secrets
      ├── SQLite persistent storage or PostgreSQL
      └─ Automatic SSL via Render
  └─ Frontend (Static Site)
      └─ Served from same domain or CDN
  └─ Monitoring & Logging
```

## Migration Path

### SQLite → PostgreSQL
1. Change `DATABASE_URL` in `.env`
2. Update Alembic configuration
3. Run `alembic upgrade head`
4. No code changes needed (SQLAlchemy abstraction)
5. Test all endpoints with new database

### Scaling Considerations
- Rate limiting already implemented at API level
- Database connection pooling via SQLAlchemy
- TMS client already async-capable
- Stateless design enables horizontal scaling

## Testing Strategy

### Unit Tests
- Language detector for all 4 supported languages
- Intent extractor for each NDR scenario
- Business rule validation (dates, slots, pincodes)
- TMS client retry logic

### Integration Tests
- End-to-end conversation flows
- TMS API integration (mocked)
- Idempotency key behavior
- Reminder system timing

### Evaluation Tests
- 300 sample conversations from pilot dataset
- Intent accuracy measurement
- Outcome accuracy measurement
- Language accuracy measurement
- TMS action correctness
- Safety violation detection
- Rescue cost calculation