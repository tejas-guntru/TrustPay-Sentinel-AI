
# TrustPay Sentinel AI

### Evidence-Driven UPI Fraud Investigation and Scam Journey Intelligence

**Investigate Before You Pay. Detect Before You Lose.**

---

## 1. Project Information

| Field | Details |
|---|---|
| Project Name | TrustPay Sentinel AI |
| Team Name | Visionaries |
| Team ID | HWA26-XDS4 |
| Event | HackWithAditya 2026 |
| Institution | Aditya University |
| Team Number | 132 |
| Seat Number | 134 |
| Hall | 4.2 |
| Team Size | 6 Members |
| Duration | 48 Hours |
| Hackathon Dates | 18–20 December 2026 |

---

## 2. Problem Statement

Existing digital payment security mechanisms primarily focus on individual transactions, authentication and previously reported fraudulent accounts.

However, sophisticated UPI scams exploit social engineering, payment intent manipulation, repeated payment requests, recipient changes and gradual financial escalation.

Users often recognize fraudulent activity only after completing a payment.

TrustPay Sentinel AI addresses this problem through evidence-driven pre-payment investigation, behavioral analysis and scam journey intelligence.

---

## 3. Proposed Solution

TrustPay Sentinel AI is a cybersecurity-focused pre-payment investigation platform that analyzes suspicious UPI payment requests, identifies relationships between multiple requests, detects potential scam journeys and provides explainable preventive warnings.

Instead of examining a payment request in isolation, TrustPay investigates the network of activity surrounding it.

### Core Objectives

- Detect suspicious payment requests before payment.
- Identify contradictions between user intent and payment details.
- Connect related historical payment requests.
- Detect coordinated scam journeys.
- Identify suspicious payment escalation.
- Generate explainable risk assessments.
- Interrupt potential scam journeys.
- Generate digital evidence reports.
- Provide multilingual fraud warnings.
- Protect sensitive information through cybersecurity controls.

---

## 4. System Architecture

```mermaid
flowchart TD
    A[UPI ID / QR / Amount] --> E[React Web Application]
    B[Payment Note and User Intent] --> E
    C[Community Reports] --> E
    D[Synthetic Request History] --> E

    E --> F[FastAPI Security Gateway]

    F --> G[Authentication and RBAC]
    G --> H[Input Validation and Rate Limiting]

    H --> I[R1 - Payment Request Analysis]
    H --> J[R2 - Scam Journey Intelligence]

    I --> I1[Intent Verification]
    I --> I2[Historical Request Analysis]
    I --> I3[Behavioral Analysis]

    J --> J1[Graph Intelligence]
    J --> J2[Message Similarity]
    J --> J3[Escalation Detection]

    I1 --> K[TrustPay Innovation Engine]
    I2 --> K
    I3 --> K
    J1 --> K
    J2 --> K
    J3 --> K

    K --> K1[PTIN]
    K --> K2[FCE]
    K --> K3[TrustRadar]
    K --> K4[Proof of Purpose]

    K1 --> L[Explainable Risk Engine]
    K2 --> L
    K3 --> L
    K4 --> L

    L --> M[Scam Journey Interruption]

    M --> N[Proceed Cautiously]
    M --> O[Verify Independently]
    M --> P[Cancel Simulated Handoff]

    M --> Q[R3 - Evidence and Reporting]
    M --> R[R5 - Multilingual Voice Alerts]
    M --> S[Trust Recovery and Appeals]

    Q --> T[(SQLite Database)]
    H --> T
    I <--> T
    J <--> T
    S --> T

    T --> U[Security Audit Logs]

    V[NFR - Testing and Performance] -.-> E
    V -.-> F
    V -.-> L
```

---

## 5. Official Hackathon Requirements

| ID | Requirement | Points | Checkpoint |
|---|---|---:|---|
| R1 | Payment Request Analysis | 10 | MC-2 |
| R2 | Scam Journey Detection | 9 | MC-2 |
| R3 | Evidence and Reporting | 7 | MC-3 |
| R4 | Role-Based Access and Payment Data Protection | 7 | MC-3 |
| R5 | Multilingual Support and Accessibility | 5 | MC-4 |
| NFR | Performance, Testing and Deployment | 4 | MC-4 |
| | **Total** | **42** | |

---

## 6. R1 - Payment Request Analysis

### Objective

Analyze individual payment requests and identify suspicious characteristics before the user completes a payment.

### Input Parameters

- UPI ID
- Payment amount
- Payment note
- User intent
- Request context
- Synthetic device identifier, when available
- Optional QR code input

### Detection Mechanisms

- UPI ID format validation
- Payment amount anomaly detection
- Payment intent verification
- Suspicious message detection
- Historical request lookup
- Recipient inconsistency detection
- Community report matching
- Behavioral pattern analysis

### Algorithms

| Algorithm | Purpose |
|---|---|
| Regular Expressions | UPI ID format validation |
| TF-IDF | Payment message feature extraction |
| Cosine Similarity | Suspicious message comparison |
| Statistical Analysis | Payment amount anomaly detection |
| Exact Identifier Matching | Historical request linking |
| Weighted Risk Scoring | Explainable risk assessment |

### Expected Output

- Risk score between 0 and 100
- Risk classification
- Evidence supporting the assessment
- Related historical requests
- Recommended preventive action
- Missing information and uncertainty

### Acceptance Criteria

- Analyze UPI ID, amount, note and context.
- Display risk score and reasons in under 2 seconds.
- Link earlier requests from the same ID or available synthetic device.
- Display a warning in understandable language.

---

## 7. R2 - Scam Journey Detection

### Objective

Identify suspicious relationships between multiple payment requests and detect coordinated scam journeys.

### Graph Intelligence

The system represents payment requests and related entities as graph nodes.

Relationships between nodes may include:

- Matching UPI identifiers
- Matching synthetic device identifiers
- Similar payment messages
- Repeated payment requests
- Temporal relationships
- Suspicious payment escalation
- Verified community reports

### Scam Journey Example

```mermaid
flowchart LR
    A[Request 1: INR 10] --> B[Request 2: INR 100]
    B --> C[Request 3: INR 500]
    C --> D[Request 4: INR 15000]
    D --> E[Escalation Detected]
    F[Similar Payment Notes] --> E
    G[Matching Recipient] --> E
    E --> H[Evidence-Based Warning]
```

### Algorithms

| Algorithm | Application |
|---|---|
| Breadth-First Search | Explore connected requests |
| Connected Components | Identify related request clusters |
| TF-IDF | Extract message features |
| Cosine Similarity | Identify similar scam messages |
| Sequential Pattern Detection | Detect payment escalation |
| Rule-Based Classification | Classify suspicious journeys |
| Graph Risk Propagation | Estimate risk from connected evidence |

### Evaluation Requirements

- 50 synthetic scam journeys.
- 50 synthetic normal journeys.
- Minimum precision of 80%.
- Minimum recall of 80%.
- Explain the pattern behind each detection.
- Display an interactive relationship graph.

The evaluation dataset must be separate from the examples used to tune detection thresholds.

---

## 8. TrustPay Core Innovations

### 8.1 PTIN

Pre-Transaction Intent Network.

PTIN investigates patterns across observed payment requests, including requests that were never completed.

It helps identify suspicious behavior before financial loss occurs.

### 8.2 FCE

Fraud Contradiction Engine.

FCE identifies inconsistencies between:

- Claimed payment purpose
- Recipient identity
- Payment direction
- Requested amount
- Historical claims
- Available supporting evidence

Example:

A person claims to be providing a refund but requests the user to authorize an outgoing payment.

The system identifies the contradiction and recommends independent verification.

### 8.3 TrustRadar

TrustRadar investigates potential risk associated with connected entities, even when a particular recipient has no direct community reports.

Risk is inferred using available relationship evidence.

An inferred relationship does not establish that a recipient is fraudulent.

### 8.4 Proof of Purpose

Proof of Purpose verifies whether a payment request matches available supporting documents.

The hackathon prototype uses digitally signed synthetic invoices to demonstrate:

- Document integrity
- Issuer verification against trusted demo keys
- Recipient consistency
- Amount consistency
- Payment purpose verification

### 8.5 Scam Journey Interruption

The system converts technical detection results into actionable preventive recommendations.

Possible outcomes:

- Proceed cautiously
- Verify independently
- Cancel simulated payment handoff

TrustPay does not directly block real banking transactions.

### 8.6 Trust Recovery

Provides an appeal and review mechanism for incorrectly flagged entities.

Verified feedback can support future risk assessments while preventing unverified reports from automatically determining fraud status.

---

## 9. Explainable Risk Engine

The risk engine combines evidence from multiple detection layers.

### Proposed Risk Model

| Risk Component | Proposed Weight |
|---|---:|
| Intent Contradictions | 25% |
| Historical Request Risk | 20% |
| Scam Journey Relationships | 20% |
| Payment Escalation | 15% |
| Suspicious Message Similarity | 10% |
| Verified Community Evidence | 10% |

### Risk Score Formula

Risk Score = Sum of (Normalized Feature Score × Feature Weight)

Feature scores are normalized between 0 and 100.

### Proposed Risk Classification

| Score | Classification | Recommendation |
|---|---|---|
| 0–29 | Low Risk | Proceed cautiously |
| 30–59 | Moderate Risk | Verify independently |
| 60–79 | High Risk | Avoid proceeding until verified |
| 80–100 | Critical Risk | Cancel simulated handoff |

These weights and thresholds are initial implementation proposals and must be calibrated using synthetic development data.

Missing evidence must not automatically be interpreted as low risk.

Risk scores represent investigative assessments, not definitive proof of fraud.

---

## 10. R3 - Evidence and Reporting

### Objective

Generate structured digital evidence and support fraud investigation and reporting.

### Features

- Evidence PDF generation
- Unique case identification
- Request details
- Risk assessment
- Scam journey graph
- Related historical requests
- Detection timestamps
- SHA-256 evidence integrity verification
- Community-reported identifiers
- Investigator dashboard
- Investigation audit logs
- Cybercrime reporting assistance

### Evidence Workflow

```mermaid
flowchart TD
    A[Suspicious Request] --> B[Create Investigation Case]
    B --> C[Collect Detection Evidence]
    C --> D[Generate Evidence PDF]
    D --> E[Calculate SHA-256 Hash]
    E --> F[Store Evidence Manifest]
    F --> G[Investigator Review]
    G --> H[Complaint Draft]
    H --> I[Official Reporting Guidance]
```

### Cybercrime Reporting

- National Cybercrime Helpline: 1930
- Official Portal: https://cybercrime.gov.in/

The prototype provides structured complaint details and reporting assistance.

Official portal prefill functionality must be verified. If unsupported, a copy-ready complaint draft will be demonstrated and the alternative confirmed with the mentor.

No synthetic complaint will be submitted to the official portal.

---

## 11. R4 - Cybersecurity and Data Protection

### Objective

Protect application data, restrict unauthorized access and maintain accountability.

### User Roles

| Role | Permissions |
|---|---|
| User | Analyze requests, view own results and submit reports |
| Investigator | Review authorized cases and investigate suspicious journeys |
| Admin | Manage roles, permissions and audit records |

### Security Architecture

```mermaid
flowchart TD
    A[Client Request] --> B[Authentication]
    B --> C[JWT Verification]
    C --> D[Role-Based Authorization]
    D --> E[Object-Level Authorization]
    E --> F[Rate Limiting]
    F --> G[Input Validation]
    G --> H[Application Logic]
    H --> I[Parameterized Database Access]
    I --> J[(SQLite Database)]
    H --> K[Audit Logging]

    C -->|Invalid Token| L[401 Unauthorized]
    D -->|Insufficient Permission| M[403 Forbidden]
    E -->|Unauthorized Resource| M
    F -->|Limit Exceeded| N[429 Too Many Requests]
    G -->|Invalid Input| O[422 Validation Error]
```

### Cybersecurity Mechanisms

- JWT authentication
- Role-Based Access Control
- Object-level authorization
- bcrypt password hashing
- HMAC-SHA256 token signature verification
- API rate limiting
- Input validation
- Parameterized SQL queries
- Sensitive data masking
- Secure environment variables
- Audit logging
- Evidence integrity verification
- Dependency vulnerability scanning
- Cross-site scripting prevention
- Secure error handling

### Free Cybersecurity Tools

| Tool | Purpose |
|---|---|
| OWASP ZAP | Web application security testing |
| pip-audit | Python dependency vulnerability scanning |
| npm audit | JavaScript dependency vulnerability scanning |
| PyJWT | Token authentication |
| bcrypt | Password hashing |
| Pydantic | Input validation |
| SlowAPI | API rate limiting |
| hashlib | SHA-256 integrity verification |
| Python Logging | Security event logging |
| Pytest and HTTPX | Automated security testing |

Security testing is restricted to authorized local or test environments.

---

## 12. R5 - Multilingual Support and Accessibility

### Supported Languages

- English
- Telugu
- Hindi

### Features

- Dynamic language switching
- Translated risk warnings
- Voice-based fraud alerts
- Accessible user interface
- Responsive mobile layout
- Regional-language audio fallback
- Replayable five-step onboarding

### Accessibility Architecture

```mermaid
flowchart LR
    A[Risk Engine Output] --> B[Translation Keys]
    B --> C[i18next]
    C --> D[English]
    C --> E[Telugu]
    C --> F[Hindi]
    D --> G[Accessible Warning Screen]
    E --> G
    F --> G
    G --> H[Web Speech API]
    H -->|Voice Unavailable| I[Bundled Audio Fallback]
```

### Tools

| Tool | Purpose |
|---|---|
| i18next | Translation management |
| react-i18next | Dynamic language switching |
| Web Speech API | Text-to-speech |
| HTML Audio | Offline audio fallback |
| CSS Media Queries | Responsive design |
| Lighthouse | Accessibility evaluation |
| Playwright | Automated accessibility flow testing |

### Acceptance Criteria

- All main screens available in three languages.
- Key alerts read aloud in the selected language.
- Support for 360px mobile screens without horizontal scrolling.
- Accessibility score of at least 90 or no critical accessibility issues.
- Replayable onboarding with no more than five steps.

---

## 13. NFR - Non-Functional Requirements

### Performance

- Payment request analysis under 2 seconds.
- Indexed database queries.
- Bounded graph traversal.
- Precomputed text features where appropriate.
- Model preloading.
- Background processing for non-critical tasks.

### Automated Testing

- Minimum 60% backend logic coverage.
- Unit tests.
- Integration tests.
- End-to-end browser tests.
- Security regression tests.

### Deployment

- Docker Compose.
- Persistent SQLite storage.
- Reproducible application setup.
- Environment variable configuration.
- One-command startup.

### Quality Assurance Architecture

```mermaid
flowchart TD
    A[TrustPay Application] --> B[Locust Performance Tests]
    A --> C[Pytest Unit Tests]
    A --> D[Playwright E2E Tests]
    A --> E[Security Tests]

    B --> F[Latency Report]
    C --> G[Coverage Report]
    D --> H[Integration Report]
    E --> I[Security Findings]

    F --> J[Quality Validation]
    G --> J
    H --> J
    I --> J

    J --> K[Docker Compose Deployment]
    K --> L[Final Demonstration]
```

---

## 14. Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | User interface |
| TypeScript | Type-safe development |
| Vite | Frontend build system |
| CSS | Responsive styling |
| Cytoscape.js | Interactive graph visualization |
| i18next | Multilingual support |

### Backend

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | REST APIs |
| Pydantic | Request validation |
| SQLite | Local database |
| Uvicorn | ASGI application server |
| ReportLab | Evidence PDF generation |

### AI and Graph Intelligence

| Technology | Purpose |
|---|---|
| NetworkX | Graph analysis |
| Scikit-learn | Text analysis and evaluation |
| NumPy | Numerical calculations |
| Pandas | Synthetic dataset processing |

### Testing and Deployment

| Technology | Purpose |
|---|---|
| Pytest | Backend testing |
| pytest-cov | Code coverage |
| HTTPX | API integration testing |
| Playwright | Browser testing |
| Locust | Performance testing |
| Lighthouse | Accessibility testing |
| Docker Compose | Application deployment |
| GitHub Free | Version control and collaboration |

All selected technologies have free or open-source options.

No paid AI APIs or commercial fraud intelligence subscriptions are required.

---

## 15. Proposed Database Design

| Table | Purpose |
|---|---|
| users | User accounts and roles |
| payment_requests | Synthetic payment request records |
| risk_assessments | Risk scores and explanations |
| graph_nodes | Scam journey entities |
| graph_edges | Relationships between entities |
| community_reports | Submitted suspicious activity reports |
| investigation_cases | Investigation records |
| evidence_files | Evidence metadata and integrity hashes |
| audit_logs | Security and investigation actions |
| appeals | Trust recovery requests |
| user_preferences | Language and onboarding preferences |

---

## 16. Proposed API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/auth/register | User registration |
| POST | /api/auth/login | Authentication |
| GET | /api/auth/me | Current user information |
| POST | /api/analyze | Analyze payment request |
| GET | /api/requests/history | Authorized request history |
| GET | /api/journeys/{id} | Scam journey details |
| GET | /api/journeys/{id}/graph | Relationship graph |
| POST | /api/reports | Submit community report |
| GET | /api/reports | Authorized report listing |
| POST | /api/cases | Create investigation case |
| GET | /api/cases/{id} | Authorized case details |
| GET | /api/cases/{id}/evidence | Export evidence PDF |
| POST | /api/appeals | Submit trust recovery appeal |
| GET | /api/admin/audit-logs | Admin audit records |
| GET | /api/health | Application health check |

Endpoint names are proposed integration contracts and must match the final implementation.

---

## 17. Proposed Project Structure

```text
TrustPay-Sentinel-AI/
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- pages/
|   |   |-- services/
|   |   |-- hooks/
|   |   |-- locales/
|   |   |-- graphs/
|   |   |-- accessibility/
|   |   `-- App.tsx
|   |-- public/
|   |   `-- audio/
|   |-- package.json
|   `-- Dockerfile
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- auth/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- intelligence/
|   |   |   |-- request_analysis.py
|   |   |   |-- graph_engine.py
|   |   |   |-- intent_engine.py
|   |   |   |-- escalation.py
|   |   |   `-- risk_engine.py
|   |   |-- innovations/
|   |   |   |-- ptin.py
|   |   |   |-- fce.py
|   |   |   |-- trust_radar.py
|   |   |   `-- proof_of_purpose.py
|   |   |-- security/
|   |   |-- evidence/
|   |   |-- database/
|   |   `-- main.py
|   |-- tests/
|   |-- requirements.txt
|   `-- Dockerfile
|
|-- datasets/
|   |-- development/
|   `-- evaluation/
|
|-- evaluation/
|-- performance/
|   `-- locustfile.py
|-- e2e/
|-- test-reports/
|-- docs/
|   |-- architecture/
|   `-- requirements/
|
|-- docker-compose.yml
|-- .env.example
|-- .gitignore
`-- README.md
```

---

## 18. Installation and Setup

### Prerequisites

- Python 3.10+
- Node.js 20 or compatible supported LTS version
- Git
- Docker Engine or eligible free Docker Desktop installation
- Docker Compose

### Clone the Repository

Replace the repository URL with the actual GitHub repository URL.

```bash
git clone <YOUR_REPOSITORY_URL>
cd TrustPay-Sentinel-AI
```

### Environment Configuration

Create a local `.env` file using `.env.example`.

```env
APP_ENV=development
DATABASE_URL=sqlite:///./trustpay.db
JWT_SECRET=REPLACE_WITH_A_RANDOM_SECRET
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
RATE_LIMIT=30/minute
DEMO_MODE=true
```

Generate a random secret before starting the application.

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit the actual `.env` file or application secrets.

### One-Command Setup

```bash
docker compose up --build
```

Proposed local application URLs:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Manual Backend Setup

```bash
cd backend

python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Linux or macOS:

```bash
source venv/bin/activate
```

Install dependencies and start the backend:

```bash
pip install -r requirements.txt

uvicorn app.main:app --reload
```

### Manual Frontend Setup

Open another terminal:

```bash
cd frontend

npm install

npm run dev
```

The final repository must include the actual Dockerfiles, dependency manifests, database initialization and synthetic dataset setup.

---

## 19. Testing

### Backend Unit Tests

Run from the backend directory:

```bash
pytest tests/ -v
```

### Code Coverage

```bash
pytest tests/ --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=60
```

### End-to-End Testing

Run from the directory containing the Playwright configuration:

```bash
npx playwright install chromium

npx playwright test

npx playwright show-report
```

### Performance Testing

Run from the repository root:

```bash
locust -f performance/locustfile.py --host=http://localhost:8000
```

Locust Dashboard:

http://localhost:8089

### Security Testing

```bash
pip-audit
```

From the frontend directory:

```bash
npm audit
```

OWASP ZAP can be used to scan the authorized local application.

---

## 20. Evaluation Metrics

### Precision

Precision = TP / (TP + FP)

### Recall

Recall = TP / (TP + FN)

### F1 Score

F1 = 2 × (Precision × Recall) / (Precision + Recall)

### Code Coverage

Coverage = Executed Statements / Total Executable Statements × 100

### Evaluation Targets

| Metric | Official Target | Actual Result |
|---|---|---|
| Synthetic Scam Journeys | 50 | Pending |
| Synthetic Normal Journeys | 50 | Pending |
| Precision | >=80% | Pending |
| Recall | >=80% | Pending |
| Analysis Time | <2 seconds | Pending |
| Backend Coverage | >=60% | Pending |
| Integration or E2E Tests | At least 1 | Pending |
| Accessibility | >=90 or no critical issues | Pending |
| Mobile Screen Support | 360px | Pending |
| Setup Commands | 1 | Pending |

Actual results will be updated after testing the completed application.

---

## 21. Team Responsibilities

| Member | Primary Responsibility |
|---|---|
| Member 1 | Frontend, user experience and graph visualization |
| Member 2 | Backend APIs, database and integration |
| Member 3 | R1 request analysis and intent verification |
| Member 4 | R2 graph intelligence and evaluation |
| Member 5 | R3 evidence generation and R4 cybersecurity |
| Member 6 | R5 accessibility, NFR testing and deployment |

All members contribute to integration, testing, documentation and final demonstration.

---

## 22. Implementation Timeline

| Checkpoint | Deadline | Deliverables |
|---|---|---|
| MC-1 | Dec 18, 10:00 PM | Architecture, design and task allocation |
| MC-2 | Dec 19, 11:00 AM | R1 and R2 working demonstration |
| MC-3 | Dec 19, 9:00 PM | R3 and R4 working; R1 and R2 complete |
| MC-4 | Dec 20, 11:00 AM | Complete application and final validation |

Each team member must make at least one GitHub commit before every Mentor Connect.

---

## 23. GitHub Collaboration

### Suggested Branches

```text
main
develop
feature/r1-request-analysis
feature/r2-scam-journey
feature/r3-evidence-reporting
feature/r4-cybersecurity
feature/r5-accessibility
feature/nfr-testing
```

### Commit Convention

```text
feat: implement payment request analysis
feat: add scam journey graph
fix: resolve authorization issue
test: add risk engine unit tests
docs: update architecture documentation
security: implement API rate limiting
```

### Final Submission Tag

After completing and validating the application:

```bash
git tag -a phase2-final -m "HackWithAditya Phase 2 Final"

git push origin phase2-final
```

---

## 24. Three-Minute Demonstration Plan

| Duration | Demonstration |
|---|---|
| 0–20 sec | Problem statement and TrustPay solution |
| 20–50 sec | Payment request analysis |
| 50–85 sec | Scam journey graph and innovations |
| 85–110 sec | Detection metrics and performance |
| 110–135 sec | Evidence PDF and reporting |
| 135–155 sec | RBAC, rate limiting and audit logs |
| 155–180 sec | Telugu voice warning and final conclusion |

---

## 25. Final Submission Checklist

- [ ] R1 payment request analysis completed
- [ ] R2 scam journey detection completed
- [ ] R3 evidence and reporting completed
- [ ] R4 cybersecurity controls completed
- [ ] R5 multilingual accessibility completed
- [ ] NFR performance requirements verified
- [ ] Minimum 80% precision achieved
- [ ] Minimum 80% recall achieved
- [ ] Minimum 60% backend coverage achieved
- [ ] Analysis completed under 2 seconds
- [ ] End-to-end test passed
- [ ] Docker Compose startup verified
- [ ] Architecture diagrams included
- [ ] Test evidence included
- [ ] Three-minute demonstration video completed
- [ ] All team member commits verified
- [ ] Repository tagged phase2-final

---

## 26. Privacy, Ethics and Project Limitations

TrustPay Sentinel AI is a hackathon cybersecurity research prototype.

- Only fictional and synthetic payment data are used.
- No real financial transactions are performed.
- No UPI PINs, OTPs or banking credentials are collected.
- No unauthorized banking or payment-provider APIs are accessed.
- Device identifiers are synthetic or explicitly available through authorized application context.
- The system does not claim access to private bank transaction histories.
- Risk scores are advisory and do not establish criminal activity.
- Community reports require verification.
- Users must independently verify suspicious payment requests.
- No synthetic reports are submitted to government reporting systems.
- Production deployment would require additional security, privacy, regulatory and payment-provider approvals.

---

## 27. Future Scope

- Authorized UPI payment-provider integrations
- Privacy-preserving cross-platform fraud intelligence
- Advanced behavioral graph analytics
- Multilingual social engineering detection
- Merchant payment verification
- Authorized threat intelligence sharing
- Privacy-preserving federated learning
- Real-time scam journey interruption through approved integrations

These features are future research directions and are outside the mandatory Phase-2 implementation scope.

---

## 28. Official References

- HackWithAditya 2026 Phase-2 Requirements Document — HWA26-XDS4
- HackWithAditya 2026 Software and Hardware Requirements — HWA26-XDS4
- National Cybercrime Reporting Portal: https://cybercrime.gov.in/
- FastAPI: https://fastapi.tiangolo.com/
- NetworkX: https://networkx.org/
- Scikit-learn: https://scikit-learn.org/
- OWASP: https://owasp.org/
- Playwright: https://playwright.dev/
- Docker: https://docs.docker.com/

---

## 29. Project Status

Phase-2 hackathon development.

The architecture, API contracts, risk thresholds and implementation plans in this README represent the proposed system design.

Implemented functionality and measured evaluation results will be updated as development progresses.

---

## Team Visionaries

### TrustPay Sentinel AI

**From Transaction-Level Detection to Scam Journey Intelligence.**

**Investigate Before You Pay.**
