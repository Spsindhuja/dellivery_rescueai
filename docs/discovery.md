# Dellivery RescueAI - Discovery Document

## Users and Stakeholders

### Primary Users
- **Customers**: D2C brand customers who failed delivery (COD orders)
- **Operations Staff**: Team members who currently manually call customers about failed deliveries
- **Delivery Partners**: Logistics personnel responsible for actual delivery attempts

### Stakeholders
- **Dellivery Product Team**: Owns the RescueAI product roadmap
- **Brand Partners**: 2,000 D2C brands using Dellivery's TMS
- **Finance Teams**: Impacted by RTO cost reduction (~₹150-₹200 per failed delivery)
- **Customer Support**: Handles escalations and human takeover scenarios

## Existing Business Workflow

### Current NDR Process
1. **Delivery Attempt**: Delivery executive attempts delivery at customer address
2. **NDR Event**: If delivery fails, NDR (Not Delivered Report) is generated with reason code
3. **Manual Follow-up**: Operations staff manually calls customer to resolve issue
4. **Reattempt Scheduling**: If resolvable, new delivery date/slot is scheduled
5. **RTO**: If unresolved, order returns to warehouse as Return to Origin
6. **Refund/Resale**: Brand processes refund or lists item for resale

### NDR Reason Codes (from pilot dataset)
- Code 8: Customer unavailable
- Code 3: Incorrect address / Customer says they did not order
- Code 5: Customer refuses delivery
- Code 2: Customer unreachable
- Code 1: Customer wants prepaid delivery

### Manual Call Process
- Operations employee reviews NDR event
- Places outbound call to customer
- Scripts available but inconsistent
- Outcomes documented ad-hoc in spreadsheets
- Reattempt scheduled via phone/ SMS
- High call volume, low success rate

## Current Operational Problems

1. **High Manual Effort**: Operations team spends significant time calling customers
2. **Low Contact Rate**: ~60% of calls go unanswered or are refused
3. **Inconsistent Scripts**: No standardized multilingual conversation flow
4. **No Language Support**: Only Hindi supported informally, no Tamil or Hinglish
5. **RTO Costs**: ₹150-₹200 per failed delivery, 18% failure rate = significant loss
6. **No PII Protection**: Customer data handled without masking
7. **No Idempotency**: Duplicate reattempts created when TMS responses are lost
8. **No Timeline**: No shipment event history visible to operations
9. **No Analytics**: No dashboard to track resolution rates, rescue percentages
10. **No STOP Handling**: Customers cannot opt-out of automated messages

## Success Metrics

### Mandatory KPIs
| Metric | Target | Current (Estimated) |
|--------|--------|---------------------|
| RTO Reduction | 50% reduction | Baseline (18% failure) |
| Rescue Percentage | 40% of NDR shipments rescued | ~20% (manual calls) |
| Average Resolution Time | < 24 hours from NDR receipt | 2-3 days (manual process) |
| Customer Contact Rate | 80%+ | ~40% (manual calls) |
| Multilingual Support | 4 languages (EN, HI, HI+L, TA) | 1 language (Hindi partial) |
| PII Violations | 0 | Unknown (no masking) |
| STOP Compliance | 100% honored | Unknown |

### Bonus KPIs
- Voice call conversion rate (if bonus 3 implemented)
- Pincode serviceability validation accuracy
- Native script response quality scores

## RTO Reduction Strategy

1. **Automated Initial Contact**: AI agent contacts customer within 1 hour of NDR event
2. **Multilingual Conversation**: Supports English, Hindi, Hinglish, Tamil
3. **Intent-Driven Resolution**: Extracts customer intent and performs appropriate TMS operation
4. **Idempotent Write-back**: Prevents duplicate reattempts even if TMS response is lost
5. **Reminder System**: One automated reminder if no response within 24 hours
6. **Human Handover**: Seamless transfer to operations staff when needed
7. **STOP Handling**: Immediate suppression after customer opts out

### Expected RTO Impact
- Current RTO rate: ~18% of COD orders
- Target RTO rate: ~9% (50% reduction)
- Annual savings per brand: ₹50,000-₹1,00,000 (depending on volume)

## Reattempt Success Measurement

### Success Criteria
- Customer confirms new delivery date/slot
- Corrected address provided and validated
- Pincode verified as serviceable
- Preference for prepaid/COD updated

### Success Tracking
- **Rescued**: Customer outcome confirmed, new delivery scheduled
- **Partial**: Some information collected, but final outcome pending
- **Failed**: Customer unreachable after reminder, or refused further attempts
- **Opt-out**: Customer sent STOP, no further automated messages

### Measurement Window
- 72 hours from NDR receipt for initial contact + reminder
- Extended timelines for complex cases (frozen after 7 days)

## Project Scope

### In-Scope
- AI-powered conversation agent for NDR resolution
- Multilingual support: English, Hindi, Hinglish, Tamil
- TMS API integration with full retry/backoff logic
- Shipment event timeline and database storage
- Operations dashboard with KPI cards
- Human takeover capability
- PII masking and safety protections
- Evaluation framework with automated endpoints
- Idempotent TMS write-back
- Reminder system (one reminder per conversation)

### Out-of-Scope
- Actual delivery execution (handled by delivery partners)
- Warehouse management system integration
- Payment processing beyond prepaid preference update
- Customer account creation/login system
- Real-time GPS tracking of delivery executives
- Integration with ERP or accounting systems
- Multi-modal communication (SMS, email only as fallback)
- Predictive analytics for delivery failure before attempt

### Constraints
- SQLite initially, with migration path to persistent database
- FastAPI + SQLAlchemy stack
- Gemini API (or equivalent) for LLM capabilities
- React + Vite + Tailwind CSS frontend
- Windows development environment
- No hardcoded customer data
- API keys never committed to repository

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| TMS API downtime | Medium | High | Exponential backoff, graceful degradation, cached state |
| LLM response inconsistency | High | Medium | Structured JSON output, business rule validation, idempotency |
| Language model coverage | Medium | Medium | Multiple language prompts, fallback to English |
| Customer abuse/manipation | Medium | High | Abuse detection, safe conversation closure, escalation |
| PII leakage | Medium | High | PII masking before LLM, log sanitization, strict data handling |
| Idempotency key collisions | Low | Medium | Stable key generation, API-side idempotency key replay |
| Rate limiting (30 req/min) | High | Medium | Rate limiter, batched operations, retry-after handling |
| Duplicate reattempts | Medium | High | Idempotency keys, operation lookup, state tracking |
| STOP not honored | Low | High | Immediate suppression, audit trail, escalation |
| Language detection errors | Medium | Medium | Confidence scoring, fallback to English, user clarification |
| Database corruption | Low | High | Transactions, regular backups, SQLite WAL mode |

## Assumptions

1. **TMS API Availability**: Sandbox API at `https://d2fx6o52qv8n2b.cloudfront.net` is accessible
2. **API Rate Limit**: 30 requests per minute per key (will throttle accordingly)
3. **Random 500 Errors**: API occasionally returns 500s, handled with retry logic
4. **Pagination**: API supports paginated responses for list endpoints
5. **Idempotency Support**: API supports idempotency keys for write operations
6. **Customer Phone Format**: Indian mobile numbers (+91-XXXXXXXXXX)
7. **Language Distribution**: Mix of English, Hindi (Devanagari), Hinglish (Romanized Hindi), Tamil (Tamil script)
8. **NDR Event Format**: Consistent JSON structure from TMS NDR webhook
9. **Customer Response Time**: Within 72 hours for initial contact + reminder
10. **Single Reminder**: One automated reminder per conversation, no repeated prompting

## Non-Scope (Explicitly Excluded)
- Do not fabricate successful test results
- Do not hardcode customer data
- Do not expose API keys in any frontend code
- Do not promise refunds or discounts through the agent
- Do not allow unauthorized address/delivery changes
- Do not skip PII masking before sending to LLM
- Do not ignore STOP requests
- Do not create duplicate TMS operations