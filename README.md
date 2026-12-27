# Dellivery RescueAI

## Project Overview
AI-powered system for rescuing failed deliveries and reducing RTO (Return to Origin) costs for 2,000 D2C brands.

## Tagline
Every Failed Delivery Deserves a Second Chance

## Problem
- ~18% of Cash-on-Delivery orders fail on first delivery attempt
- Common reasons: customer unreachable, incorrect address, customer says they did not order, customer refuses delivery, customer unavailable
- Every failed delivery becoming RTO costs brands ₹150–₹200
- Currently, operations employees manually call customers

## Solution
Dellivery RescueAI - an AI-powered WhatsApp-style chat interface that:
- Contacts customers automatically
- Understands their language (English, Hindi, Hinglish, Tamil)
- Resolves delivery problems
- Updates the Transport Management System (TMS)
- Reduces RTO costs by rescuing failed deliveries

## Features

### Mandatory
1. AI-powered customer conversation agent
2. Multilingual conversation support (English, Hindi, Hinglish, Tamil)
3. TMS API integration with retry logic and idempotency
4. Automated NDR resolution
5. Shipment event timeline
6. Operations dashboard with KPI cards
7. Human takeover capability
8. PII protection and safety measures
9. Evaluation framework with automated endpoints

### Bonus
1. Pincode serviceability validation
2. Native Hindi and Tamil script responses
3. Outbound automated voice calls for non-responsive customers

## Architecture

```text
TMS NDR Event
    |
    v
FastAPI Backend
    |
    v
Agent Orchestrator
    +---- Language Detection
    +---- Intent Extraction
    +---- Conversation State
    +---- Business Rule Validation
    v
Customer Chat Interface (React + Vite + Tailwind)
    v
Structured Customer Outcome
    v
Validation and Authorization
    v
TMS API Write-back
    v
Database and Shipment Timeline
    v
Operations Dashboard
```

## Quick Start (Windows CMD, Python 3.11+, no Node needed)
```bat
cd dellivery-rescueai
copy .env.example backend\.env
notepad backend\.env
start.bat
```
Skip the `copy` if you already have `backend\.env`. Set `TMS_API_KEY`. Database tables are created on startup.
Dashboard: http://127.0.0.1:8000/ui/ (API docs: /docs). Tests: `cd backend && venv\Scripts\python -m pytest`

Limits: replies are rule-based (Gemini settings are unused); operator endpoints have no login, so keep it on localhost.
The `frontend/` React folder is an unfinished earlier UI and is not used.


## Live demo
https://dellivery-rescueai-ij83.onrender.com/ui/
Username: ops
Password:Topsecret:@1
## Test login
User `ops`, password as set in `OPS_PASSWORD`.

## Feature status
Working live on Windows: TMS connection, NDR list, conversation, verified reattempt. 28 tests passed before the login, timeline, filters and chat were added.
Not done: NDR polling/webhook, per-brand config, voice calls, LLM.

## AI usage log
- Claude: bug fixes, ops console, customer chat, login, timeline, setup debugging, these docs.
- Add any other tools you used here.

## Evaluation Endpoints

- `POST /api/eval/conversations` - Start a conversation for a given AWB
- `POST /api/eval/conversations/{id}/messages` - Send a customer message

## License
Proprietary - Dellivery Internal Use
