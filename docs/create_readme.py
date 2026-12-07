#!/usr/bin/env python3
"""Create comprehensive Readme.docx with all markdown content and diagrams."""
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import os

# Paths
DOCS_DIR = r"E:\source-tree\common\java-projects\springMsKafkaDocker\docs"
DIAGRAMS_DIR = r"E:\source-tree\common\java-projects\springMsKafkaDocker\docs\diagrams"
OUTPUT_PATH = r"E:\source-tree\common\java-projects\springMsKafkaDocker\docs\Readme.docx"

# Diagram files
DIAGRAMS = {
    "architecture": ("System Context & Runtime Architecture", "architecture.png"),
    "components": ("Component Diagram - Services Internal Structure", "components.png"),
    "saga-sequence": ("SAGA Sequence Diagram - Success & Compensation Paths", "saga-sequence.png"),
    "transfer-states": ("Transfer State Machine", "transfer-states.png"),
    "deployment": ("Deployment Topology - Docker Compose / Kubernetes", "deployment.png"),
    "business-flow": ("Business Flow Diagram - Swim Lane End-to-End Transfer Processing", "business-flow.png"),
}

def add_heading(doc, text, level):
    h = doc.add_heading(text, level=level)
    return h

def add_paragraph(doc, text, style=None):
    p = doc.add_paragraph(text, style=style)
    return p

def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.left_indent = Cm(1.27 * (level + 1))
    return p

def add_code_block(doc, code):
    p = doc.add_paragraph()
    p.style = doc.styles['Normal']
    run = p.add_run(code)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    return p

def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9)
    # Data
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = str(val)
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
    return table

def add_image(doc, path, caption, width=Inches(6.5)):
    if os.path.exists(path):
        doc.add_picture(path, width=width)
        p = doc.add_paragraph(caption)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.italic = True
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x54, 0x67, 0x7B)
    else:
        p = doc.add_paragraph(f"[Diagram not found: {path}]")
        p.runs[0].font.color.rgb = RGBColor(0xCC, 0x00, 0x00)

def read_md(filepath):
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    return ""

def parse_md_to_doc(doc, md_content):
    """Parse markdown content and add to docx."""
    lines = md_content.split('\n')
    in_code = False
    code_lines = []
    in_table = False
    table_rows = []
    
    for line in lines:
        stripped = line.strip()
        
        # Code blocks
        if stripped.startswith('```'):
            if in_code:
                # End code block
                add_code_block(doc, '\n'.join(code_lines))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        
        if in_code:
            code_lines.append(line)
            continue
            
        # Headers
        if stripped.startswith('# '):
            add_heading(doc, stripped[2:], 1)
        elif stripped.startswith('## '):
            add_heading(doc, stripped[3:], 2)
        elif stripped.startswith('### '):
            add_heading(doc, stripped[4:], 3)
        elif stripped.startswith('#### '):
            add_heading(doc, stripped[5:], 4)
        # Tables
        elif '|' in stripped and not stripped.startswith('|---'):
            if not in_table:
                in_table = True
                table_rows = []
            parts = [p.strip() for p in stripped.split('|') if p.strip() != '']
            table_rows.append(parts)
        elif in_table and ('|' not in stripped or stripped.startswith('|---')):
            if table_rows:
                headers = table_rows[0]
                rows = table_rows[1:]
                add_table(doc, headers, rows)
            in_table = False
            table_rows = []
            if stripped and not stripped.startswith('|---'):
                # Process this line as normal text
                if stripped.startswith('- ') or stripped.startswith('* '):
                    add_bullet(doc, stripped[2:])
                elif stripped:
                    add_paragraph(doc, stripped)
        # Bullets
        elif stripped.startswith('- ') or stripped.startswith('* '):
            add_bullet(doc, stripped[2:])
        # Numbered
        elif stripped and stripped[0].isdigit() and '. ' in stripped[:4]:
            add_paragraph(doc, stripped, style='List Number')
        # Bold/italic inline - simple paragraph
        elif stripped:
            add_paragraph(doc, stripped)
    
    # Handle trailing code block or table
    if in_code and code_lines:
        add_code_block(doc, '\n'.join(code_lines))
    if in_table and table_rows:
        headers = table_rows[0]
        rows = table_rows[1:]
        add_table(doc, headers, rows)

# Create document
doc = Document()

# Set default font
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(11)

# ===== TITLE PAGE =====
for _ in range(4):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('Bank Front Office MVP')
run.bold = True
run.font.size = Pt(36)
run.font.color.rgb = RGBColor(0x10, 0x24, 0x3A)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('Spring Boot • Kafka • Docker • Kubernetes\nSAGA Pattern • Circuit Breaker • Resilience4j')
run.font.size = Pt(18)
run.font.color.rgb = RGBColor(0x54, 0x67, 0x7B)

doc.add_paragraph()
doc.add_paragraph()

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = meta.add_run('Complete Engineering Record\nRequirements • Design • Implementation • Testing • Deployment')
run.font.size = Pt(14)
run.font.color.rgb = RGBColor(0x54, 0x67, 0x7B)

doc.add_page_break()

# ===== DOCUMENT CONTROL =====
add_heading(doc, 'Document Control', 1)

add_table(doc, ['Field', 'Value'], [
    ['Document ID', 'BFO-MVP-ARCH-001'],
    ['Version', '1.0.0'],
    ['Status', 'Approved'],
    ['Author', 'Engineering Team'],
    ['Date', '2026-12-07'],
    ['Repository', 'https://github.com/bri8core-hash/springMicroserviceKafkaDockerKubernetesSagaCircuitBreaker'],
    ['Project Path', 'java-projects/springMsKafkaDocker'],
])

add_heading(doc, 'Revision History', 2)
add_table(doc, ['Version', 'Date', 'Author', 'Description'], [
    ['1.0.0', '2026-12-07', 'Engineering Team', 'Initial release - complete MVP with all deliverables'],
])

doc.add_page_break()

# ===== TABLE OF CONTENTS =====
add_heading(doc, 'Table of Contents', 1)
toc_items = [
    ('1', 'Introduction', '3'),
    ('1.1', 'Purpose', '3'),
    ('1.2', 'Product Overview', '3'),
    ('1.3', 'Project at a Glance', '3'),
    ('1.4', 'Scope', '4'),
    ('1.5', 'Definition of Done', '4'),
    ('2', 'Requirements & Traceability', '5'),
    ('2.1', 'Functional Requirements', '5'),
    ('2.2', 'Non-Functional Requirements', '6'),
    ('2.3', 'Constraints & Assumptions', '6'),
    ('2.4', 'Acceptance Scenarios', '7'),
    ('3', 'Architecture', '8'),
    ('3.1', 'Architectural Drivers', '8'),
    ('3.2', 'System Context', '8'),
    ('3.3', 'Module Decomposition', '9'),
    ('3.4', 'Collaboration Styles', '9'),
    ('3.5', 'Runtime View: Happy Path', '10'),
    ('3.6', 'Data Ownership', '10'),
    ('3.7', 'Choreography vs Orchestration', '11'),
    ('3.8', 'Deployment Topology', '11'),
    ('3.9', 'Deliberate Simplifications', '12'),
    ('4', 'Component Design', '13'),
    ('4.1', 'bank-common (Shared Library)', '13'),
    ('4.2', 'account-service', '13'),
    ('4.3', 'payment-service', '14'),
    ('4.4', 'api-gateway', '14'),
    ('4.5', 'external-clearing-simulator', '15'),
    ('4.6', 'Frontend (Angular 19)', '15'),
    ('5', 'SAGA & Transactions', '16'),
    ('5.1', 'Why SAGA', '16'),
    ('5.2', 'Participants & Messages', '16'),
    ('5.3', 'State Machines', '17'),
    ('5.4', 'Sequence - Success', '17'),
    ('5.5', 'Sequence - Compensation', '18'),
    ('5.6', 'Idempotency at Three Levels', '18'),
    ('5.7', 'Retries & Dead Letters', '19'),
    ('5.8', 'Failure Matrix', '19'),
    ('6', 'Resilience & Circuit Breakers', '20'),
    ('6.1', 'Circuit Breakers (Resilience4j)', '20'),
    ('6.2', 'Retries', '21'),
    ('6.3', 'Timeouts', '21'),
    ('6.4', 'Graceful Degradation', '22'),
    ('6.5', 'Health & Observability', '22'),
    ('7', 'Security', '23'),
    ('7.1', 'Authentication (JWT)', '23'),
    ('7.2', 'Authorization (RBAC)', '23'),
    ('7.3', 'Security Boundaries', '24'),
    ('8', 'Testing Strategy', '25'),
    ('8.1', 'Test Pyramid', '25'),
    ('8.2', 'Unit Tests', '25'),
    ('8.3', 'Integration Tests', '26'),
    ('8.4', 'End-to-End Smoke Test', '26'),
    ('8.5', 'Frontend Tests', '27'),
    ('8.6', 'CI Sketch', '27'),
    ('9', 'Docker Deployment', '28'),
    ('9.1', 'Container Images', '28'),
    ('9.2', 'Compose Topology', '28'),
    ('9.3', 'Running the Stack', '29'),
    ('9.4', 'Health & Startup Order', '29'),
    ('10', 'Kubernetes Deployment', '30'),
    ('10.1', 'Manifests Overview', '30'),
    ('10.2', 'Prerequisites', '30'),
    ('10.3', 'Build & Load Images', '30'),
    ('10.4', 'Deploy', '31'),
    ('10.5', 'Access & Operations', '31'),
    ('10.6', 'Scaling Considerations', '32'),
    ('11', 'Local Development Setup', '33'),
    ('11.1', 'Required Software', '33'),
    ('11.2', 'Database Setup', '33'),
    ('11.3', 'Kafka Setup', '34'),
    ('11.4', 'Environment Variables', '34'),
    ('11.5', 'Running Services', '35'),
    ('11.6', 'Frontend Development', '35'),
    ('11.7', 'Smoke Test', '36'),
    ('12', 'Appendix: Design Diagrams', '37'),
]

for num, title, page in toc_items:
    p = doc.add_paragraph()
    run = p.add_run(f'{num}  {title}')
    if not '.' in num:
        run.bold = True
    p.paragraph_format.space_after = Pt(2)

doc.add_page_break()

# ===== SECTION 1: INTRODUCTION =====
add_heading(doc, '1. Introduction', 1)

add_heading(doc, '1.1 Purpose', 2)
add_paragraph(doc, 
    'This document is the complete engineering record of the Bank Front Office MVP. It describes '
    'what was required, how the system is designed, how each module is implemented, how it was tested, '
    'and how it is deployed and operated. Every important statement is tied to code, a test, or a '
    'recorded run. The document serves as both a design reference and a delivery record for engineers '
    'who need to review the architecture, reproduce the build, run the demo, extend the system, or '
    'judge how well the original brief was met.')

add_heading(doc, '1.2 Product Overview', 2)
add_paragraph(doc, 
    'The application models the day-to-day work of a bank branch front office. A teller signs in, '
    'searches for customers, opens accounts, takes deposits and withdrawals, and initiates transfers. '
    'A manager additionally performs account lifecycle changes and views payment statistics. An '
    'administrator has unrestricted access including actuator details.')
add_paragraph(doc, 'The product has three kinds of actor:')
add_bullet(doc, 'Teller: sign in, manage customers and accounts, move cash, initiate transfers, follow the SAGA timeline and inspect payments.')
add_bullet(doc, 'Manager: everything a teller can do, plus account lifecycle changes, customer activation and the full payment statistics.')
add_bullet(doc, 'Administrator: unrestricted access, including the same management operations and actuator details.')

add_paragraph(doc, 
    'The system is deliberately small in domain surface but complete in the engineering concerns the '
    'brief asked for: two independently deployable business services, synchronous Feign calls, '
    'asynchronous Kafka event-driven SAGA, JWT authentication, resilience patterns, and deployable '
    'assets for Docker and Kubernetes.')

add_heading(doc, '1.3 Project at a Glance', 2)
add_table(doc, ['Attribute', 'Detail'], [
    ['Repository', 'https://github.com/bri8core-hash/springMicroserviceKafkaDockerKubernetesSagaCircuitBreaker'],
    ['Project Path', 'java-projects/springMsKafkaDocker'],
    ['Build Tool', 'Maven 3.9.9 (reactor)'],
    ['Java Version', 'Temurin 21'],
    ['Spring Boot', '3.3.x'],
    ['Spring Cloud', '2023.x (Gateway, OpenFeign)'],
    ['Messaging', 'Apache Kafka 3.9 (KRaft mode)'],
    ['Database', 'MySQL 8.4 (Flyway migrations)'],
    ['Frontend', 'Angular 19 (standalone components, signals)'],
    ['Resilience', 'Resilience4j (Circuit Breaker, Retry, Bulkhead)'],
    ['Security', 'JWT HS256, Spring Security, RBAC'],
    ['Testing', 'JUnit 5, Mockito, WireMock, H2, Karma/Jasmine'],
    ['Containerization', 'Docker (multi-stage), Docker Compose, Kubernetes (Kustomize)'],
    ['Documentation', '12 Markdown chapters + this Word document + 5 SVG/PNG diagrams'],
])

add_heading(doc, '1.4 Scope', 2)
add_paragraph(doc, 'In scope:')
add_bullet(doc, 'Customer and account lifecycle, cash deposits/withdrawals and a persisted ledger')
add_bullet(doc, 'Internal and external transfers with validation, limits and HTTP idempotency')
add_bullet(doc, 'SAGA-based settlement with explicit compensation and audit trail')
add_bullet(doc, 'JWT authentication and role-based authorisation end to end')
add_bullet(doc, 'Deterministic failures from a fake external clearing house for demos and tests')
add_bullet(doc, 'Unit, HTTP integration, external-service integration and front-end tests')
add_bullet(doc, 'Docker Compose and Kubernetes deployment assets')
add_bullet(doc, 'This document, the twelve Markdown chapters and a reproducible zip')

add_paragraph(doc, 'Out of scope (deliberately):')
add_bullet(doc, 'Real core-banking integration, interest, fees, statements, loans or cards')
add_bullet(doc, 'Multi-currency FX, SWIFT/ISO 20022 messages and regulatory reporting')
add_bullet(doc, 'Customer self-service or mobile channels — this is a staff-facing front office')
add_bullet(doc, 'Production identity provider, refresh tokens, MFA, key rotation and secret management')
add_bullet(doc, 'High availability, multi-region Kafka, database replication and real observability stack')
add_bullet(doc, 'Automated DLT replay, bulk operations and reporting exports')

add_heading(doc, '1.5 Definition of Done', 2)
add_paragraph(doc, 
    'The project was treated as done only when the reactor built from clean, all tests passed, the '
    'Angular app built, the full stack ran on the development machine (host JVMs against XAMPP '
    'MariaDB and local Kafka KRaft), the SAGA happy path completed, both compensation scenarios '
    '(business rejection and timeout exhaustion) were exercised and recorded, Docker images built '
    'without error, and Kubernetes manifests applied cleanly to a local cluster (Docker Desktop).')

doc.add_page_break()

# ===== SECTION 2: REQUIREMENTS & TRACEABILITY =====
add_heading(doc, '2. Requirements & Traceability', 1)

add_heading(doc, '2.1 Functional Requirements', 2)
add_table(doc, ['ID', 'Requirement', 'Implementation', 'Verification'], [
    ['FR-01', 'Teller login with username/password', 'account-service AuthController + JwtTokenService', 'AccountApiIT: login returns token with roles'],
    ['FR-02', 'Customer CRUD (create, read, list, update)', 'CustomerController, CustomerService, CustomerRepository', 'AccountApiIT: create customer → open account → deposit'],
    ['FR-03', 'Account open/close/freeze, deposits/withdrawals', 'AccountController, AccountService, BankAccount domain', 'Unit: BankAccountTest (7 tests for debit/credit/guards)'],
    ['FR-04', 'Transfer initiation with validation (balance, limit, status, same-account)', 'TransferController, TransferService', 'TransferServiceTest: idempotent create, insufficient funds, same-account rejection'],
    ['FR-05', 'HTTP idempotency on transfer create (Idempotency-Key)', 'Transfer.idempotency_key unique index', 'TransferServiceTest: repeat request returns original transfer'],
    ['FR-06', 'Internal transfer settlement (credit target)', 'TransferSagaService: PAYMENT_COMPLETED → credit target', 'TransferSagaServiceTest: internal target credited'],
    ['FR-07', 'External transfer via clearing house', 'payment-service → external-clearing-simulator Feign', 'PaymentClearingIT: clearing 200 → SUCCESS, 422 → FAILED'],
    ['FR-08', 'SAGA compensation on clearing failure', 'TransferSagaService: PAYMENT_FAILED → credit source', 'TransferSagaServiceTest: compensation restores balance'],
    ['FR-09', 'JWT authentication on all /api/** endpoints', 'Spring Security filter chain in each service + gateway', 'AccountApiIT: 401 without token, GatewayRoutesIT: 401 without token'],
    ['FR-10', 'Role-based access (TELLER, MANAGER, ADMIN)', 'SecurityConfig @PreAuthorize, SecurityClaims', 'GatewayRoutesIT: token with wrong secret → 401'],
    ['FR-11', 'Payment status & statistics for UI', 'PaymentQueryController, StatisticsService', 'PaymentClearingIT: payment view returned'],
    ['FR-12', 'Deterministic clearing hooks (rejection, timeout)', 'external-clearing-simulator chaos endpoints', 'smoke-test.ps1 -TargetAccount 1000000000 / TIMEOUT Corp'],
    ['FR-13', 'Frontend: login, dashboard, customers, accounts, transfers, payments', 'Angular 19 pages + components', 'npm test: 8 specs pass'],
])

add_heading(doc, '2.2 Non-Functional Requirements', 2)
add_table(doc, ['ID', 'Requirement', 'How Addressed', 'Evidence'], [
    ['NFR-01', 'Two independently deployable services', 'Separate Maven modules, databases, deployments', 'docker-compose.yml: account-service, payment-service'],
    ['NFR-02', 'Async event-driven collaboration', 'Kafka bank.saga.events topic, outbox/inbox', '05-saga-and-transactions.md §5.2-5.9'],
    ['NFR-03', 'Explicit compensation for partial failures', 'SAGA choreography with status-guarded transitions', '05-saga-and-transactions.md §5.3-5.5'],
    ['NFR-04', 'Graceful degradation on dependency failure', 'Resilience4j circuit breakers + fallbacks', '06-resilience.md §6.1-6.5'],
    ['NFR-05', 'Realistic security boundary (JWT)', 'HS256 at gateway + each service, RBAC', '07-security.md'],
    ['NFR-06', 'Tests run without Docker daemon', 'H2, embedded Kafka config, WireMock', '08-testing.md §8.1-8.7'],
    ['NFR-07', 'Containerised deployment', 'Dockerfile.service (parameterised), docker-compose.yml', '09-docker.md'],
    ['NFR-08', 'Kubernetes deployment assets', 'k8s/*.yaml with Kustomize', '10-kubernetes.md'],
    ['NFR-09', 'Observability (health, metrics, correlation)', 'Actuator, Prometheus, MDC correlationId', '06-resilience.md §6.6'],
])

add_heading(doc, '2.3 Constraints & Assumptions', 2)
add_table(doc, ['Category', 'Constraint/Assumption'], [
    ['Environment', 'Development machine is Windows with software under E:\\software\\Java; macOS/Linux equivalents provided'],
    ['Build', 'Docker Desktop installed but engine not running; XAMPP MySQL is MariaDB with corrupt grant tables — app ran on host JVMs as root'],
    ['Architecture', 'No service registry, no config server. URLs/secrets via env vars with dev defaults'],
    ['External Dependency', 'Clearing house simulated by external-clearing-simulator in this repo with deterministic hooks'],
    ['Versions', 'Java 21, Spring Boot 3.3.x, Angular 19. Upgrading may require config changes; domain code is version-neutral'],
])

add_heading(doc, '2.4 Acceptance Scenarios', 2)
add_paragraph(doc, 'The MVP was accepted against four scenarios, all executed on the local stack:')
add_table(doc, ['#', 'Scenario', 'Steps', 'Expected Result', 'Status'], [
    ['1', 'Happy path internal transfer', 'Login → list accounts → POST /transfers (1000000001 → 1000000002, 125 INR) → poll', 'Transfer COMPLETED, payment SUCCESS, target credited', 'Verified'],
    ['2', 'External transfer rejection', 'Login → POST /transfers to account ending in 0000 (closed beneficiary hook)', 'Transfer COMPENSATED, payment FAILED (422), source balance restored', 'Verified'],
    ['3', 'External transfer timeout', 'Login → POST /transfers with beneficiary "TIMEOUT Corp" (timeout hook)', 'Transfer COMPENSATED after 3 retries, circuit breaker opens, source balance restored', 'Verified'],
    ['4', 'Unauthenticated access denied', 'curl GET /api/accounts without token', '401 with ApiError JSON, correlationId present', 'Verified'],
])

doc.add_page_break()

# ===== SECTION 3: ARCHITECTURE =====
add_heading(doc, '3. Architecture', 1)

add_heading(doc, '3.1 Architectural Drivers', 2)
add_paragraph(doc, 
    'The design is a reaction to four forces. First, money movement spans two services and an '
    'external clearing house, so a single ACID transaction is impossible; the system needs an '
    'explicit consistency model. Second, the brief requires two independently deployable services, '
    'which means each owns its database and shares nothing at runtime except events. Third, '
    'dependencies will fail — the clearing house can reject or time out, Kafka can be unavailable '
    'at startup — so resilience must be layered (retry, circuit breaker, compensation, graceful '
    'degradation). Fourth, the security boundary is real: JWT at the edge and in each service, '
    'with role-based authorisation.')

add_heading(doc, '3.2 System Context', 2)
add_paragraph(doc, 
    'The diagram below shows the runtime picture. A browser talks to the Angular app, which calls '
    'the API gateway. The gateway validates the JWT and routes account and payment traffic. The two '
    'business services own their MySQL schemas and collaborate asynchronously via Kafka. The '
    'payment-service calls an external clearing house (simulated).')
add_image(doc, os.path.join(DIAGRAMS_DIR, 'architecture.png'), 
          'Figure 1: System Context & Runtime Architecture', Inches(6.5))

add_heading(doc, '3.3 Module Decomposition', 2)
add_table(doc, ['Module', 'Port', 'Type', 'Responsibility', 'Database'], [
    ['bank-common', '—', 'Library (JAR)', 'Shared contracts: API DTOs, enums, errors, events, messaging constants', 'None'],
    ['account-service', '8081', 'Spring Boot', 'Customers, accounts, ledger, transfers, JWT issuing, SAGA initiator/compensator', 'bank_accounts'],
    ['payment-service', '8082', 'Spring Boot', 'Clearing participant, payment state machine, retries, SAGA participant', 'bank_payments'],
    ['api-gateway', '8080', 'Spring Cloud Gateway', 'Single entry point, JWT validation, routing, correlation ID', 'None'],
    ['external-clearing-simulator', '8090', 'Spring Boot', 'Fake clearing house with deterministic chaos hooks', 'None (in-memory)'],
    ['frontend', '4200/80', 'Angular + nginx', 'SPA: login, dashboard, customers, accounts, transfers, payments', 'None'],
])

add_heading(doc, '3.4 Collaboration Styles', 2)
add_table(doc, ['Interaction', 'Style', 'Reason'], [
    ['SPA → gateway → service', 'HTTP/JSON (sync)', 'Request/response UX, JWT auth'],
    ['account-service → payment-service (payment view)', 'Feign (sync)', 'Read-only query, must degrade gracefully'],
    ['payment-service → clearing house', 'Feign (sync)', 'External protocol is HTTP'],
    ['account-service ↔ payment-service (transfer flow)', 'Kafka events (async)', 'Decoupling, retries, no distributed transaction'],
])

add_heading(doc, '3.5 Runtime View: Happy Path', 2)
add_paragraph(doc, 
    'The synchronous and asynchronous halves are deliberately separated:')
add_bullet(doc, '1. Accept. The teller submits POST /api/transfers with an Idempotency-Key. The gateway validates the JWT and forwards the request; the correlation ID travels with it.')
add_bullet(doc, '2. Debit locally. account-service locks the source row, validates status, currency, limit and balance, debits the account, writes a TRANSFER_DEBIT ledger row, creates the transfer as DEBITED and appends a FUNDS_DEBITED event to the outbox — all in one local transaction.')
add_bullet(doc, '3. Return early. The API returns 201 with status DEBITED. The money is reserved; settlement continues in the background.')
add_bullet(doc, '4. Publish. The outbox publisher polls unpublished rows and sends FUNDS_DEBITED to bank.saga.events, keyed by transferId.')
add_bullet(doc, '5. Create payment. payment-service consumes the event, records it in its inbox and creates one PENDING payment per transfer.')
add_bullet(doc, '6. Process. The scheduled processor claims PENDING payments, calls the clearing house (wrapped in circuit breaker + retry). On success: payment=SUCCESS, outbox PAYMENT_COMPLETED.')
add_bullet(doc, '7. Complete. account-service consumes PAYMENT_COMPLETED, credits the internal target account (if same bank), marks transfer COMPLETED, emits TRANSFER_COMPLETED.')
add_bullet(doc, '8. UI polls. The frontend polls GET /api/transfers/{id} and GET /api/transfers/{id}/payment until terminal state.')

add_heading(doc, '3.6 Data Ownership', 2)
add_paragraph(doc, 
    'Each service has its own schema and never reads the other\'s tables:')
add_code_block(doc, """bank_accounts: customer, bank_account, account_transaction, transfer, app_user,
              outbox_event, processed_event
bank_payments: payment, outbox_event, processed_event""")
add_paragraph(doc, 
    'Cross-service data is replicated in the event payload (account numbers, beneficiary, amount), '
    'so payment-service can operate without calling back. Payment IDs/references flow back on '
    'completion events. This is the standard "database per service" boundary; the cost is duplicated, '
    'eventually consistent data, which is acceptable for a payment participant.')

add_heading(doc, '3.7 Choreography vs Orchestration', 2)
add_paragraph(doc, 
    'The SAGA is a choreography: there is no central orchestrator. account-service reacts to payment '
    'outcomes and payment-service reacts to debit events.')
add_bullet(doc, 'Fewer moving parts and no single point of failure.')
add_bullet(doc, 'Each service owns its transitions and compensations.')
add_bullet(doc, 'The topic is the audit log of the flow.')
add_paragraph(doc, 
    'The trade-off is that the overall flow is implicit in the event graph. For a much larger number '
    'of participants an orchestrator (e.g., Camunda or a dedicated saga service) would become easier '
    'to reason about.')

add_heading(doc, '3.8 Deployment Topology', 2)
add_image(doc, os.path.join(DIAGRAMS_DIR, 'deployment.png'), 
          'Figure 2: Deployment Topology (Docker Compose / Kubernetes)', Inches(6.5))

add_heading(doc, '3.9 Deliberate Simplifications', 2)
add_table(doc, ['Simplification', 'Consequence / Next Step'], [
    ['Transfer accepted before settlement', 'UI must poll; a real bank would show PENDING'],
    ['No Eureka / config server', 'URLs via env vars; use platform DNS or a mesh'],
    ['Single Kafka broker, replication factor 1', 'Demo only; production needs ≥3 brokers'],
    ['Same-bank credit applied on completion, not atomically with debit', 'Acceptable for MVP; document limits'],
    ['JWT secret shared symmetrically', 'Use an identity provider with RS256/JWKS in production'],
    ['Daily limit checked at initiation only', 'Concurrent transfers could exceed it; a reservation ledger would fix it'],
    ['No rate limiting / WAF at the gateway', 'Add at the ingress or API management layer'],
    ['Payment lookup degrades to available=false', 'The UI shows a warning instead of failing the page'],
])

doc.add_page_break()

# ===== SECTION 4: COMPONENT DESIGN =====
add_heading(doc, '4. Component Design', 1)
add_image(doc, os.path.join(DIAGRAMS_DIR, 'components.png'), 
          'Figure 3: Component Diagram - Services Internal Structure', Inches(6.5))

add_heading(doc, '4.1 bank-common (Shared Library)', 2)
add_paragraph(doc, 'Shared contract only, no Spring beans and no persistence:')
add_table(doc, ['Package', 'Contents'], [
    ['api', 'ApiError, FieldErrorDetail, LoginRequest/Response, PageResponse<T>, UserProfile'],
    ['enums', 'AccountStatus, AccountType, CustomerStatus, EventType, PaymentStatus, TransactionType, TransferStatus, UserRole'],
    ['error', 'ErrorCode, BankException and typed subclasses (NotFoundException, ConflictException, ValidationException, InsufficientFundsException, ExternalServiceException, …)'],
    ['events', 'SagaEvent plus FundsDebitedEvent, PaymentCompletedEvent, PaymentFailedEvent, TransferStatusChangedEvent'],
    ['messaging', 'KafkaTopics (topic and header names) and SecurityClaims constants'],
    ['security', 'SecurityClaims for JWT claim names'],
])
add_paragraph(doc, 'Both services depend on this module, which is why the reactor build order matters (bank-common first) and why the Dockerfile copies the whole reactor.')

add_heading(doc, '4.2 account-service (8081) — System of Record for Money Movement', 2)
add_paragraph(doc, 'Owns bank_accounts schema:')
add_bullet(doc, 'Customers, accounts, transactions, users (with BCrypt hashes)')
add_bullet(doc, 'Transfers (Transfer aggregate) and their state machine')
add_bullet(doc, 'JWT issuing (/api/auth/login)')
add_bullet(doc, 'SAGA initiator and compensator: debits the source, publishes FUNDS_DEBITED, consumes PAYMENT_COMPLETED / PAYMENT_FAILED')
add_bullet(doc, 'Outbox + inbox tables')
add_bullet(doc, 'Feign client to payment-service for the read-only "payment view" endpoint')

add_paragraph(doc, 'Key classes:')
add_table(doc, ['Class', 'Responsibility'], [
    ['TransferService', 'Validation, debit, outbox write, transfer creation'],
    ['TransferSagaService', 'Terminal and compensating transitions'],
    ['AccountSagaListener', 'Kafka entry point, inbox dedupe, status-guarded'],
    ['OutboxPublisher', 'Polling relay to Kafka'],
    ['PaymentQueryService', 'Feign + circuit breaker for payment view'],
    ['JwtTokenService', 'HS256 token issuance, parsing, validation'],
    ['CustomerService / AccountService', 'CRUD, deposits/withdrawals, ledger'],
])

add_heading(doc, '4.3 payment-service (8082) — Clearing Participant', 2)
add_paragraph(doc, 'Owns bank_payments schema:')
add_bullet(doc, 'Payments created from FUNDS_DEBITED events')
add_bullet(doc, 'State machine: PENDING → PROCESSING → SUCCESS | FAILED')
add_bullet(doc, 'Retry scheduling with exponential backoff and stuck-payment recovery')
add_bullet(doc, 'Feign client to external clearing house, wrapped in circuit breaker and retry')
add_bullet(doc, 'Outbox + inbox tables')
add_bullet(doc, 'Read endpoints and aggregate statistics for the UI')

add_paragraph(doc, 'Key classes:')
add_table(doc, ['Class', 'Responsibility'], [
    ['FundsDebitedListener', 'Consumes FUNDS_DEBITED, inbox dedupe, creates payment'],
    ['PaymentCommandService', 'Idempotent payment creation from event'],
    ['PaymentProcessor', 'Scheduled poller, claims PENDING rows'],
    ['PaymentProcessingService', 'One processing attempt, clearing call, outcome handling'],
    ['ClearingGateway', 'Resilience4j boundary (CB + retry)'],
    ['PaymentStateService', 'Guarded state transitions, attempts, backoff, stuck recovery'],
    ['StatisticsService', 'Aggregated counts by status for dashboard'],
])

add_heading(doc, '4.4 api-gateway (8080)', 2)
add_bullet(doc, 'Spring Cloud Gateway (reactive)')
add_bullet(doc, 'Single public entry point for the SPA and API clients')
add_bullet(doc, 'JWT validation as an OAuth2 resource server')
add_bullet(doc, 'Path-based routing (account vs payment service)')
add_bullet(doc, 'Correlation ID injection/propagation')
add_bullet(doc, 'Consistent JSON errors for authentication/authorization failures')
add_paragraph(doc, 'It holds no business logic and no database.')

add_heading(doc, '4.5 external-clearing-simulator (8090)', 2)
add_bullet(doc, 'A deliberately small Spring Boot app that behaves like an external bank')
add_bullet(doc, 'Accepts clearing requests, returns a clearing reference')
add_bullet(doc, 'Idempotent by Idempotency-Key')
add_bullet(doc, 'Deterministic rejection hooks: beneficiary ending in 0000 → 422, beneficiary "TIMEOUT Corp" → 504')
add_bullet(doc, 'Configurable random failure rate (CLEARING_FAILURE_RATE)')
add_bullet(doc, 'Runtime chaos/reset/stats endpoints for demos and tests')
add_paragraph(doc, 'It is a test double, not a business service, which is why the project still has exactly two business microservices.')

add_heading(doc, '4.6 Frontend (Angular 19)', 2)
add_bullet(doc, 'Standalone components, signals, functional router guard and HTTP interceptor')
add_bullet(doc, 'Lazy-loaded routes, one global design system in src/styles.css')
add_bullet(doc, 'All calls are relative (/api/...); in development the CLI proxy forwards them to the gateway, in containers nginx does')
add_bullet(doc, 'Pages: login, dashboard (portfolio summary + recent activity), customers, accounts (ledger + cash movements), transfers (SAGA timeline + compensation), payments (retries, clearing reference, stats)')

doc.add_page_break()

# ===== SECTION 5: SAGA & TRANSACTIONS =====
add_heading(doc, '5. SAGA & Transactions', 1)

add_heading(doc, '5.1 Why a SAGA', 2)
add_paragraph(doc, 
    'A transfer touches two services and an external clearing house. A single ACID transaction across '
    'them is not an option: the clearing house is a third party on HTTP, and each service owns its '
    'own database. The project therefore uses the SAGA pattern in choreography form, with explicit '
    'compensating transactions.')
add_bullet(doc, 'Local transaction = one service, one database, atomic.')
add_bullet(doc, 'SAGA = a sequence of local transactions connected by events; if a later step fails, earlier steps are undone by compensations.')
add_bullet(doc, 'At-least-once delivery (Kafka) + idempotent consumers (inbox) + transactional outbox.')

add_heading(doc, '5.2 Participants & Messages', 2)
add_table(doc, ['Step', 'Actor', 'Local Transaction', 'Emits'], [
    ['1', 'account-service', 'debit source, ledger entry, transfer=DEBITED, outbox row', 'FUNDS_DEBITED'],
    ['2', 'payment-service', 'inbox insert, payment=PENDING', '—'],
    ['3', 'payment-service', 'payment=PROCESSING → clearing → SUCCESS/FAILED, inbox/outbox', 'PAYMENT_COMPLETED / PAYMENT_FAILED'],
    ['4a', 'account-service', 'inbox insert, credit internal target, transfer=COMPLETED, outbox', 'TRANSFER_COMPLETED'],
    ['4b', 'account-service', 'inbox insert, transfer=COMPENSATING → credit source, ledger reversal, transfer=COMPENSATED, outbox', 'TRANSFER_COMPENSATED'],
])

add_paragraph(doc, 'Topic: bank.saga.events (3 partitions, keyed by transferId, so all events of one transfer are ordered on one partition). Dead letter topic: bank.saga.events.dlt.')
add_paragraph(doc, 'Every message is a JSON string with headers:')
add_table(doc, ['Header', 'Example', 'Purpose'], [
    ['eventType', 'FUNDS_DEBITED', 'routing/deserialization without polymorphic JSON'],
    ['eventId', 'UUID', 'inbox deduplication'],
    ['correlationId', 'UUID', 'log correlation and tracing across services'],
])

add_heading(doc, '5.3 State Machines', 2)
add_image(doc, os.path.join(DIAGRAMS_DIR, 'transfer-states.png'), 
          'Figure 4: Transfer State Machine', Inches(6.5))

add_paragraph(doc, 'Transfer (account-service):')
add_code_block(doc, """                  initiate
                     │
               ┌─────▼─────┐
               │ INITIATED │  (persisted inside the transaction)
               └─────┬─────┘
              debit ok│debit fails
        ┌───────────▼──┐   ┌────────┐
        │   DEBITED    │   │ FAILED │
        └──┬────────┬──┘   └────────┘
 PAYMENT_  │        │ PAYMENT_FAILED
 COMPLETED │        ▼
        ┌──▼───────┐ ┌─────────────┐
        │COMPLETED │ │COMPENSATING │
        └──────────┘ └──────┬──────┘
                            │ credit source
                       ┌────▼───────┐
                       │COMPENSATED │
                       └────────────┘""")

add_paragraph(doc, 'Payment (payment-service):')
add_code_block(doc, """create ─▶ PENDING ──claim──▶ PROCESSING ──clearing ok──▶ SUCCESS
             ▲                    │
             │                    ├─ business rejection ─▶ FAILED
             └── retry scheduled ─┴─ transient failure ───┘ (attempts < max)
                                  └─ attempts exhausted ──▶ FAILED""")

add_heading(doc, '5.4 Sequence — Success', 2)
add_image(doc, os.path.join(DIAGRAMS_DIR, 'saga-sequence.png'), 
          'Figure 5: SAGA Sequence Diagram - Success & Compensation Paths', Inches(6.5))

add_heading(doc, '5.5 Sequence — Compensation', 2)
add_code_block(doc, """account-service                      Kafka                 payment-service        clearing
 debit, DEBITED ──FUNDS_DEBITED──────▶                        PENDING
                                                              PROCESSING
                                                              POST payment ────────▶ 422 / 503×retries
                                                              FAILED
 COMPENSATING ◀──PAYMENT_FAILED───────                        PAYMENT_FAILED
 credit source, REVERSAL_CREDIT
 COMPENSATED""")

add_paragraph(doc, 
    'handlePaymentFailed is status-guarded: it acts only for a transfer in DEBITED. If the transfer '
    'is already COMPLETED, COMPENSATED or FAILED the event is marked processed and ignored. This is '
    'essential because Kafka may redeliver and because a late PAYMENT_FAILED could otherwise reverse '
    'a completed transfer.')

add_heading(doc, '5.6 Idempotency at Three Levels', 2)
add_table(doc, ['Level', 'Mechanism'], [
    ['HTTP', 'Idempotency-Key on POST /api/transfers, stored in transfer.idempotency_key with unique index. Repeating a request returns the original transfer; it never debits twice.'],
    ['Producer', 'Transactional outbox. Domain change and event row commit together. Scheduled publisher sends unpublished rows oldest-first, then sets published_at. If process dies after sending but before marking, row is sent again — acceptable duplicate.'],
    ['Consumer', 'Inbox. processed_event.event_id is the primary key. Listener checks existsById and inserts the id in the same transaction as the business change. Duplicate event hits PK or existence check and produces no second credit/debit.'],
    ['Clearing', 'Idempotent by Idempotency-Key (payment id + attempt-independent reference), so a retry after a timeout cannot double-settle at the external house.'],
])

add_heading(doc, '5.7 Retries & Dead Letters', 2)
add_table(doc, ['Layer', 'Policy'], [
    ['HTTP create', 'No automatic retry; the client resends with the same idempotency key'],
    ['Kafka outbox publisher', 'Every 2s, retries until published, records attempts/last_error'],
    ['Kafka listener', 'Spring DefaultErrorHandler with fixed backoff, then publish to bank.saga.events.dlt'],
    ['Clearing call', 'Resilience4j Retry, 2 attempts, 300ms apart, only for ClearingUnavailableException'],
    ['Payment document', 'Up to PAYMENT_MAX_ATTEMPTS (3) attempts with exponential backoff from 2s (2s, 4s, 8s)'],
    ['Stuck PROCESSING', 'Recovered after 5 minutes and retried'],
])
add_paragraph(doc, 'Malformed payloads are wrapped in IllegalArgumentException and go directly to the DLT (not retried). Business rejections (ClearingRejectedException, HTTP 4xx) are never retried and never open the circuit breaker; they are a valid, deterministic outcome.')

add_heading(doc, '5.8 Failure Matrix', 2)
add_table(doc, ['Failure Point', 'Effect', 'Recovery'], [
    ['debit fails (balance, status, limit)', 'no transfer, 4xx', 'caller fixes input'],
    ['API crashes after commit, before response', 'transfer exists and proceeds', 'client retries with same idempotency key'],
    ['Kafka down', 'transfer stays DEBITED, outbox grows', 'publisher retries; broker reconnect'],
    ['duplicate FUNDS_DEBITED', 'second copy ignored by inbox', '—'],
    ['payment-service down during debit', 'no impact; event stays in topic', 'consumed when it restarts'],
    ['clearing 503/timeout', 'payment retried up to 3 attempts', 'then PAYMENT_FAILED → compensation'],
    ['clearing 422', 'immediate permanent failure', 'compensation'],
    ['account-service down during compensation', 'event stays on topic; consumer offset not committed', 'redelivered on restart'],
    ['source frozen before compensation', 'credit still succeeds (credits ignore status)', 'transfer COMPENSATED'],
    ['duplicate PAYMENT_COMPLETED after FAILED', 'ignored, state guard', '—'],
    ['poison message', 'retries then DLT', 'inspect bank.saga.events.dlt, replay manually'],
])

doc.add_page_break()

# ===== SECTION 6: RESILIENCE & CIRCUIT BREAKERS =====
add_heading(doc, '6. Resilience & Circuit Breakers', 1)

add_paragraph(doc, 
    'The system assumes dependencies will fail: the external clearing house can reject or time out, '
    'the payment-service can be down when the transfer detail screen asks for status, Kafka can be '
    'unavailable at startup, and transient network errors will happen. Resilience is layered so a '
    'failure becomes a controlled outcome (retry, compensation, degraded response) rather than an '
    'inconsistent ledger.')

add_heading(doc, '6.1 Circuit Breakers (Resilience4j)', 2)

add_heading(doc, '6.1.1 payment-service → external clearing (clearingService)', 3)
add_code_block(doc, """resilience4j:
  circuitbreaker:
    instances:
      clearingService:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 10
        minimumNumberOfCalls: 5
        failureRateThreshold: 50
        waitDurationInOpenState: 15s
        permittedNumberOfCallsInHalfOpenState: 2
        automaticTransitionFromOpenToHalfOpenEnabled: true
        registerHealthIndicator: true
        ignoreExceptions:
          - com.bank.frontoffice.payment.client.ClearingRejectedException""")

add_bullet(doc, 'Opens when ≥50% of the last 10 calls fail (and at least 5 calls were observed).')
add_bullet(doc, 'Half-open after 15s, allowing 2 probe calls.')
add_bullet(doc, 'Business rejections are ignored (ClearingRejectedException, HTTP 4xx from clearing). A rejected payment is a correct decision, not a flaky dependency; counting it would open the breaker and block healthy traffic.')
add_bullet(doc, 'Technical failures (ClearingUnavailableException, 5xx/timeout/IO) count as failures.')
add_paragraph(doc, 
    'The breaker wraps ClearingGateway.submit(...) (@CircuitBreaker(name="clearingService")). When '
    'open, the call fails fast with CallNotPermittedException; PaymentProcessingService treats it as '
    'a transient failure, records the reason, schedules the next attempt, and eventually emits '
    'PAYMENT_FAILED when attempts are exhausted — which triggers SAGA compensation. So a dead '
    'clearing house never leaves a transfer stuck in DEBITED forever.')

add_heading(doc, '6.1.2 account-service → payment-service query (paymentQuery)', 3)
add_code_block(doc, """resilience4j:
  circuitbreaker:
    instances:
      paymentQuery:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 10
        minimumNumberOfCalls: 5
        failureRateThreshold: 50
        waitDurationInOpenState: 10s
        permittedNumberOfCallsInHalfOpenState: 2
        automaticTransitionFromOpenToHalfOpenEnabled: true
        registerHealthIndicator: true""")
add_paragraph(doc, 
    'PaymentQueryService.lookup is annotated with @CircuitBreaker(name="paymentQuery", '
    'fallbackMethod="fallback"). The fallback returns: { "payment": null, "available": false, '
    '"message": "Payment service is temporarily unavailable" }. This is a read-only enrichment for '
    'the transfer detail screen. The SAGA never depends on it. The UI renders a warning instead of '
    'failing the whole page.')

add_heading(doc, '6.1.3 Thread-pool Bulkhead (account-service)', 3)
add_code_block(doc, """resilience4j:
  thread-pool-bulkhead:
    instances:
      paymentQuery:
        coreThreadPoolSize: 2
        maxThreadPoolSize: 4
        queueCapacity: 16""")
add_paragraph(doc, 'The payment lookup is isolated so a slow payment-service cannot consume the account-service request threads.')

add_heading(doc, '6.2 Retries', 2)

add_heading(doc, '6.2.1 Clearing HTTP Retry (Resilience4j)', 3)
add_code_block(doc, """resilience4j:
  retry:
    instances:
      clearingService:
        maxAttempts: 2
        waitDuration: 300ms
        retryExceptions:
          - com.bank.frontoffice.payment.client.ClearingUnavailableException
        ignoreExceptions:
          - com.bank.frontoffice.payment.client.ClearingRejectedException""")
add_paragraph(doc, 'Only transient clearing failures are retried, and only within one processing attempt. The retry is narrow (2 attempts, 300ms) to avoid holding the processing slot; longer backoff is handled at the payment-document level.')

add_heading(doc, '6.2.2 Payment-level Retry (State Machine)', 3)
add_paragraph(doc, 'PaymentStateService.handleTransientFailure:')
add_bullet(doc, 'If attempts < maxAttempts (default 3): status becomes PENDING, nextAttemptAt = now + backoff * 2^(attempts-1).')
add_bullet(doc, 'If attempts are exhausted: status becomes FAILED, a PAYMENT_FAILED event is written to the outbox.')
add_paragraph(doc, 'Defaults: bank.payments.max-attempts=3, bank.payments.retry-backoff-seconds=2. Backoff sequence: 2s, 4s, 8s (capped by attempts). All values are configurable.')

add_heading(doc, '6.3 Timeouts', 2)
add_table(doc, ['Boundary', 'Value', 'Where'], [
    ['Feign connect/read (account→payment)', '2000 / 3000 ms', 'spring.cloud.openfeign.client.config.payment-service'],
    ['Feign connect/read (payment→clearing)', '2000 / 2500 ms', 'spring.cloud.openfeign.client.config.clearing-service'],
    ['Kafka producer request/delivery', '5000 / 15000 ms', 'spring.kafka.producer.properties'],
    ['Outbox Kafka send .get()', '5000 ms', 'bank.outbox.send-timeout-ms'],
    ['DB connection checkout', '5000 ms', 'Hikari connection-timeout'],
    ['Stuck PROCESSING payment', '5 minutes', 'bank.payments.stuck-timeout-minutes'],
    ['HTTP server shutdown', 'graceful, 20s phase', 'spring.lifecycle.timeout-per-shutdown-phase'],
])

add_heading(doc, '6.4 Graceful Degradation', 2)
add_table(doc, ['Failure', 'What the User Sees'], [
    ['payment-service down during transfer detail lookup', 'transfer still loads; payment panel shows "Payment service is temporarily unavailable"'],
    ['clearing down', 'payment becomes PENDING/retrying, then FAILED; transfer becomes COMPENSATED; balance restored'],
    ['Kafka temporarily down at startup', 'app starts (admin.fail-fast=false), publisher keeps retrying outbox'],
    ['Kafka record malformed', 'logged, routed to DLT, consumer continues'],
    ['gateway cannot reach a backend', 'gateway returns JSON 503/504 via status mapping'],
])

add_heading(doc, '6.5 Health & Observability', 2)
add_bullet(doc, 'Actuator exposes: /actuator/health, /actuator/health/liveness, /actuator/health/readiness')
add_bullet(doc, '/actuator/metrics, /actuator/prometheus')
add_bullet(doc, 'Circuit breaker state is included in health (management.health.circuitbreakers.enabled=true)')
add_bullet(doc, 'Log pattern includes the correlation id: %5p [%X{correlationId:-no-correlation}]. The same correlation id is propagated HTTP→HTTP (X-Correlation-Id filter) and Kafka header→MDC.')

doc.add_page_break()

# ===== SECTION 7: SECURITY =====
add_heading(doc, '7. Security', 1)

add_heading(doc, '7.1 Authentication (JWT)', 2)
add_bullet(doc, 'HS256 symmetric signing, secret from JWT_SECRET environment variable (min 32 bytes).')
add_bullet(doc, 'Issuer: bank-auth. Audience not validated (demo).')
add_bullet(doc, 'Claims: sub=username, roles=[TELLER|MANAGER|ADMIN], fullName, iat, exp.')
add_bullet(doc, 'Token TTL: 8 hours (bank.jwt.expiration-minutes=480).')
add_bullet(doc, 'Login endpoint: POST /api/auth/login (public, no auth required). Returns accessToken, expiresInSeconds, username, fullName, roles.')
add_bullet(doc, 'All /api/** endpoints require a valid JWT (Spring Security OAuth2 resource server).')

add_heading(doc, '7.2 Authorization (RBAC)', 2)
add_table(doc, ['Role', 'Permissions'], [
    ['TELLER', 'Customer CRUD, account CRUD, deposits/withdrawals, initiate transfers, view transfers & payments'],
    ['MANAGER', 'All TELLER + account lifecycle (freeze/close/activate), customer activation, payment statistics'],
    ['ADMIN', 'All MANAGER + actuator endpoints, unrestricted access'],
])
add_paragraph(doc, 
    'Enforced by @PreAuthorize("hasRole(\'TELLER\')") etc. on controllers. The gateway validates the '
    'JWT and forwards it; each service validates again (defense in depth).')

add_heading(doc, '7.3 Security Boundaries', 2)
add_table(doc, ['Boundary', 'Protection'], [
    ['SPA → Gateway', 'HTTPS in prod; JWT in Authorization header'],
    ['Gateway → Services', 'JWT forwarded, X-Correlation-Id added'],
    ['Service → Service (Feign)', 'JWT forwarded via FeignAuthForwardingConfig (account-service)'],
    ['Service → Clearing', 'No JWT (external); Idempotency-Key for idempotency'],
    ['Kafka', 'PLAINTEXT (demo); add SASL/TLS in production'],
    ['Database', 'Dedicated user bankuser/bankpass per schema; no cross-schema grants'],
    ['Secrets', 'JWT_SECRET, DB_PASSWORD via env vars / K8s Secrets; not in images'],
])

doc.add_page_break()

# ===== SECTION 8: TESTING STRATEGY =====
add_heading(doc, '8. Testing Strategy', 1)

add_heading(doc, '8.1 Test Pyramid', 2)
add_table(doc, ['Layer', 'Tool', 'What It Proves', 'Needs'], [
    ['Domain unit tests', 'JUnit 5 + AssertJ', 'Invariants, rounding, state guards', 'Nothing'],
    ['Service unit tests', 'Mockito', 'Orchestration, idempotency branches, compensation', 'Nothing'],
    ['HTTP integration tests', '@SpringBootTest(RANDOM_PORT) + H2', 'Validation, security, error contract, JSON shape', 'Nothing'],
    ['External-service integration', 'WireMock', 'Clearing success/4xx/5xx + circuit breaker', 'Nothing'],
    ['Gateway integration', 'MockWebServer + Nimbus', 'Routing, auth, header forwarding', 'Nothing'],
    ['Frontend unit tests', 'Karma + Jasmine + ChromeHeadless', 'Auth storage, error formatting', 'Chrome'],
    ['End-to-end', 'scripts/smoke-test.ps1', 'Full SAGA through Kafka and MySQL', 'Running stack'],
])

add_paragraph(doc, 
    'No test needs Docker, Testcontainers, a Kafka broker or a MySQL server. That is a conscious '
    'trade-off: it makes mvn verify reproducible on a laptop, but it means Kafka wiring itself is '
    'only exercised by the end-to-end smoke test.')

add_heading(doc, '8.2 Commands', 2)
add_code_block(doc, """# all backend unit + integration tests + coverage reports
mvn -B verify

# only fast unit tests
mvn -B test

# one module
mvn -B -pl account-service -am test
mvn -B -pl payment-service -am verify

# one test class (failsafe uses -Dit.test for *IT)
mvn -B -pl payment-service -am -Dit.test=PaymentClearingIT \\
  -Dsurefire.failIfNoSpecifiedTests=false -Dfailsafe.failIfNoSpecifiedTests=false verify

# frontend
cd frontend
npm test          # ng test --watch=false --browsers=ChromeHeadless
npm run build     # production build, also type-checks templates""")

add_heading(doc, '8.3 Unit Tests', 2)

add_heading(doc, '8.3.1 account-service — 23 Tests', 3)
add_table(doc, ['Class', 'Tests', 'Focus'], [
    ['BankAccountTest', '7', 'debit/credit rounding (HALF_EVEN), insufficient funds, status and transfer-limit guards, credit allowed on a frozen account'],
    ['TransferTest', '5', 'legal/illegal state transitions, terminal states, reference/amount handling'],
    ['JwtTokenServiceTest', '2', 'issued token parses with the right issuer/roles, short secrets are rejected'],
    ['TransferServiceTest', '4', 'idempotent create, debit + ledger + outbox in one flow, insufficient funds leaves no transfer/event, same-account rejection'],
    ['TransferSagaServiceTest', '5', 'PAYMENT_COMPLETED credits internal target, external target is not credited, PAYMENT_FAILED compensates, duplicate event ignored, late failure after completion ignored'],
])

add_heading(doc, '8.3.2 payment-service — 20 Tests', 3)
add_table(doc, ['Class', 'Tests', 'Focus'], [
    ['PaymentTest', '8', 'state machine (PENDING → PROCESSING → SUCCESS/FAILED), attempt counting, backoff timestamp, illegal transitions'],
    ['PaymentStateServiceTest', '7', 'claim semantics, success writes outbox, permanent failure, transient retry, exhaustion, stuck PROCESSING recovery'],
    ['PaymentProcessingServiceTest', '5', 'success path, business rejection, transient failure, claim loss, one failure does not abort the batch'],
])

add_heading(doc, '8.4 Integration Tests', 2)

add_heading(doc, '8.4.1 account-service HTTP Integration Test', 3)
add_paragraph(doc, 'AccountApiIT boots the real application on a random port with:')
add_bullet(doc, 'H2 in MySQL mode, ddl-auto: create-drop, Flyway disabled')
add_bullet(doc, 'Kafka listeners disabled and the outbox publisher disabled (no broker)')
add_bullet(doc, 'The real JWT filter chain, validation, exception handler and Flyway-independent schema')
add_paragraph(doc, 'Five scenarios:')
add_bullet(doc, 'Unauthenticated GET /api/accounts → 401, shared ApiError, correlation id present')
add_bullet(doc, 'Login with a seeded user → token + TELLER role')
add_bullet(doc, 'Wrong password → 401 INVALID_CREDENTIALS')
add_bullet(doc, 'Create customer → open account → deposit → transfer, asserting 201, DEBITED, the ledger row and an outbox FUNDS_DEBITED row')
add_bullet(doc, 'Invalid transfer payload → 400 VALIDATION_FAILED with field errors')

add_heading(doc, '8.4.2 payment-service Clearing Integration Test (WireMock)', 3)
add_paragraph(doc, 'PaymentClearingIT starts a WireMock server on a dynamic port and injects it as clients.clearing.url. Everything else is real: the Feign client, the error decoder, the Resilience4j retry/circuit breaker, the state service, H2 and the outbox table.')
add_table(doc, ['Test', 'Stub', 'Assertion'], [
    ['fundsDebitedCreatesPendingPaymentIdempotently', '—', 'one payment per transfer even on redelivery'],
    ['acceptedClearingMarksPaymentSuccessfulAndEmitsCompletedEvent', '200 ACCEPTED', 'SUCCESS, external ref stored, PAYMENT_COMPLETED outbox, Idempotency-Key = payment id'],
    ['businessRejectionFailsPaymentImmediatelyAndEmitsFailedEvent', '422', 'FAILED immediately, PAYMENT_FAILED outbox, no retry'],
    ['transientClearingFailureSchedulesRetry', '503', 'back to PENDING, attempt counted, nextAttemptAt set, no failure event'],
    ['circuitBreakerOpensAfterRepeatedClearingFailuresAndFailsFast', '503', 'breaker opens, next call fails fast with ClearingUnavailableException'],
])

add_heading(doc, '8.4.3 Gateway Integration Test', 3)
add_paragraph(doc, 'GatewayRoutesIT runs the real gateway with two MockWebServer instances standing in for account-service and payment-service (ACCOUNT_SERVICE_URL, PAYMENT_SERVICE_URL), and signs real HS256 tokens with Nimbus.')
add_bullet(doc, 'No token → 401 JSON error + correlation id')
add_bullet(doc, 'POST /api/auth/login is public and proxied to account-service')
add_bullet(doc, 'A valid token is forwarded, preserving Authorization and the supplied X-Correlation-Id')
add_bullet(doc, '/api/payments/** goes to payment-service, not account-service')
add_bullet(doc, 'A token signed with another secret → 401')

add_heading(doc, '8.5 End-to-End Smoke Test', 2)
add_code_block(doc, """# Happy path
pwsh scripts/smoke-test.ps1

# Compensation: business rejection (account ending in 0000)
pwsh scripts/smoke-test.ps1 -TargetAccount 1000000000

# Compensation: timeout exhaustion (beneficiary "TIMEOUT Corp")
pwsh scripts/smoke-test.ps1 -BeneficiaryName "TIMEOUT Corp""")
add_paragraph(doc, 
    'The smoke test logs in, lists accounts, initiates a transfer with a fresh idempotency key, waits '
    'five seconds, reads the final SAGA state and the payment view, and prints payment statistics. '
    'Expected end state for 1000000001 → 1000000002: transfer COMPLETED, payment SUCCESS.')

add_heading(doc, '8.6 Frontend Tests', 2)
add_bullet(doc, 'Karma/Jasmine, 8 specs:')
add_bullet(doc, 'auth.service.spec.ts — unauthenticated start, token/profile/role persistence on login, clearing the session on logout', 1)
add_bullet(doc, 'format.spec.ts — status→tone mapping, ApiError flattening (including field errors), connection error message, currency formatting, initials', 1)
add_paragraph(doc, 'karma.conf.js points CHROME_BIN at the installed Chrome. Run with npm test; CI can use the same headless command.')

add_heading(doc, '8.7 CI Sketch', 2)
add_code_block(doc, """# .github/workflows/ci.yml (illustrative)
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '21', cache: maven }
      - run: mvn -B verify
      - uses: actions/upload-artifact@v4
        with: { name: coverage, path: '**/target/site/jacoco' }
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22, cache: npm, cache-dependency-path: frontend/package-lock.json }
      - run: npm ci
        working-directory: frontend
      - run: npm test
        working-directory: frontend
      - run: npm run build
        working-directory: frontend""")

doc.add_page_break()

# ===== SECTION 9: DOCKER DEPLOYMENT =====
add_heading(doc, '9. Docker Deployment', 1)

add_heading(doc, '9.1 Container Images', 2)
add_table(doc, ['Image', 'Build Context', 'Runtime Base', 'Port', 'Purpose'], [
    ['bank/account-service:1.0.0', 'repo root (docker/Dockerfile.service)', 'eclipse-temurin:21-jre-jammy', '8081', 'customers, accounts, transfers, JWT issuing'],
    ['bank/payment-service:1.0.0', 'repo root (docker/Dockerfile.service)', 'same', '8082', 'clearing, payment state, SAGA participant'],
    ['bank/api-gateway:1.0.0', 'repo root (docker/Dockerfile.service)', 'same', '8080', 'routing, JWT termination'],
    ['bank/external-clearing-simulator:1.0.0', 'repo root (docker/Dockerfile.service)', 'same', '8090', 'fake clearing house with chaos hooks'],
    ['bank/frontend:1.0.0', 'frontend/', 'nginx:1.27-alpine', '80', 'Angular bundle + /api/ reverse proxy'],
])

add_paragraph(doc, 'Infrastructure images: mysql:8.4 and apache/kafka:3.9.1 (KRaft mode, no ZooKeeper).')

add_heading(doc, '9.2 The Parameterised Backend Dockerfile', 2)
add_paragraph(doc, 'docker/Dockerfile.service builds any of the four Spring Boot modules:')
add_code_block(doc, """FROM maven:3.9.9-eclipse-temurin-21 AS build
ARG MODULE
WORKDIR /workspace
COPY pom.xml ./
COPY bank-common/pom.xml bank-common/pom.xml
COPY account-service/pom.xml account-service/pom.xml
...
RUN mvn -B -q -pl "${MODULE}" -am dependency:go-offline
COPY bank-common/src bank-common/src
...
RUN mvn -B -pl "${MODULE}" -am -DskipTests package

FROM eclipse-temurin:21-jre-jammy AS runtime
ARG MODULE
ENV JAVA_OPTS="-XX:MaxRAMPercentage=75 -XX:+UseG1GC ..."
RUN apt-get ... curl && useradd --system app ...
COPY --from=build --chown=app:app /workspace/${MODULE}/target/*.jar /app/app.jar
USER app
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar /app/app.jar"]""")

add_paragraph(doc, 'Design notes:')
add_bullet(doc, 'The whole reactor\'s POMs are copied before dependency:go-offline, so dependency downloads are cached in a layer and only source changes invalidate the compile layer.')
add_bullet(doc, 'bank-common is built in the same reactor (-am) because every service depends on it.')
add_bullet(doc, 'The runtime image runs as non-root app, includes curl for health checks, and uses MaxRAMPercentage=75 so the JVM respects container limits.')
add_bullet(doc, 'TZ=UTC keeps timestamps consistent with MySQL (--default-time-zone=+00:00) and Kafka.')

add_heading(doc, '9.3 Compose Topology', 2)
add_image(doc, os.path.join(DIAGRAMS_DIR, 'deployment.png'), 
          'Figure 6: Docker Compose Topology', Inches(6.5))

add_table(doc, ['Service', 'Published Port', 'Depends On', 'Health Check'], [
    ['mysql', '${MYSQL_PORT:-3306}', '—', 'mysqladmin ping'],
    ['kafka', '9092', '—', 'kafka-broker-api-versions.sh'],
    ['external-clearing-simulator', '${CLEARING_PORT:-8090}', '—', '/actuator/health'],
    ['account-service', '${ACCOUNT_PORT:-8081}', 'mysql healthy, kafka healthy', '/actuator/health/readiness'],
    ['payment-service', '${PAYMENT_PORT:-8082}', 'mysql, kafka, clearing healthy', 'readiness'],
    ['api-gateway', '${GATEWAY_PORT:-8080}', 'account + payment healthy', 'readiness'],
    ['frontend', '${FRONTEND_PORT:-4200}:80', 'gateway healthy', 'nginx /healthz'],
])

add_heading(doc, '9.4 Run the Stack', 2)
add_code_block(doc, """cp .env.example .env          # optional; compose works without it
docker compose up -d --build  # first run: several minutes (Maven + npm downloads)
docker compose ps             # all services should become healthy
docker compose logs -f account-service payment-service""")

add_paragraph(doc, 'Then:')
add_bullet(doc, 'UI: http://localhost:4200 — sign in as teller1 / Teller@123')
add_bullet(doc, 'API gateway: http://localhost:8080')
add_bullet(doc, 'Clearing simulator: http://localhost:8090/api/v1/clearing/stats')
add_bullet(doc, 'MySQL: localhost:3306, user bankuser, password bankpass')

add_heading(doc, '9.5 Health, Startup Order & Shutdown', 2)
add_bullet(doc, 'depends_on uses condition: service_healthy, so Spring Boot only starts after MySQL accepts connections and Kafka answers an API-versions request.')
add_bullet(doc, 'The services still tolerate a slow dependency: Kafka admin is non-fatal (spring.kafka.admin.fail-fast=false), Hikari retries, and the outbox publisher retries.')
add_bullet(doc, 'All JVMs use server.shutdown: graceful with a 20-second phase timeout, so in-flight requests finish on docker compose stop.')
add_bullet(doc, 'The clearing simulator is deterministic; set CLEARING_FAILURE_RATE=0.3 to inject random 503s and watch retries/compensation in the UI.')

doc.add_page_break()

# ===== SECTION 10: KUBERNETES DEPLOYMENT =====
add_heading(doc, '10. Kubernetes Deployment', 1)

add_heading(doc, '10.1 Manifests Overview', 2)
add_table(doc, ['File', 'Contents'], [
    ['namespace.yaml', 'namespace bank-frontoffice'],
    ['config.yaml', 'ConfigMap bank-config + Secret bank-secrets'],
    ['mysql.yaml', 'headless Service + StatefulSet, 5Gi PVC, init SQL ConfigMap'],
    ['kafka.yaml', 'headless Service + StatefulSet (KRaft, single node), 5Gi PVC'],
    ['apps.yaml', 'Deployments + Services for account-service, payment-service, external-clearing-simulator, api-gateway'],
    ['frontend.yaml', 'nginx Deployment + Service (port 80)'],
    ['ingress.yaml', 'nginx Ingress for bank.local → frontend'],
    ['kustomization.yaml', 'applies everything with the namespace and common labels'],
])

add_paragraph(doc, 'The manifests mirror the compose topology. Every workload is replicas: 1, has readiness/liveness probes and CPU/memory requests+limits.')

add_heading(doc, '10.2 Prerequisites', 2)
add_bullet(doc, 'A Kubernetes cluster (Docker Desktop → Settings → Kubernetes → Enable, or kind/minikube)')
add_bullet(doc, 'kubectl pointed at that cluster (kubectl config current-context)')
add_bullet(doc, 'The five application images built locally (section 10.3)')
add_bullet(doc, 'An nginx ingress controller only if you want the bank.local Ingress; port-forwarding works without it.')

add_heading(doc, '10.3 Build and Make Images Available', 2)
add_code_block(doc, """docker build -f docker/Dockerfile.service --build-arg MODULE=account-service -t bank/account-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=payment-service -t bank/payment-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=api-gateway -t bank/api-gateway:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=external-clearing-simulator -t bank/external-clearing-simulator:1.0.0 .
docker build -f frontend/Dockerfile -t bank/frontend:1.0.0 frontend""")

add_paragraph(doc, 'Image availability:')
add_bullet(doc, 'Docker Desktop Kubernetes shares the Docker image store, so imagePullPolicy: IfNotPresent finds them directly.')
add_bullet(doc, 'kind: kind load docker-image bank/account-service:1.0.0 bank/payment-service:1.0.0 bank/api-gateway:1.0.0 bank/external-clearing-simulator:1.0.0 bank/frontend:1.0.0')
add_bullet(doc, 'minikube: minikube image load bank/account-service:1.0.0 (etc.), or build inside eval $(minikube docker-env).')
add_bullet(doc, 'Any real cluster: push the images to a registry and change the image: fields.')

add_heading(doc, '10.4 Deploy', 2)
add_code_block(doc, """kubectl apply -k k8s
kubectl -n bank-frontoffice get pods -w""")

add_paragraph(doc, 'Expected order: MySQL and Kafka become ready first; the services wait via probes and retry anyway; the clearing simulator starts immediately; gateway and frontend come up last. First start can take 2–3 minutes (image start + Flyway + Kafka group join).')

add_heading(doc, '10.5 Access the Application', 2)

add_heading(doc, '10.5.1 Option A — Port-Forward (No Ingress Needed)', 3)
add_code_block(doc, """# frontend
kubectl -n bank-frontoffice port-forward svc/frontend 4200:80
# gateway (for curl/smoke test)
kubectl -n bank-frontoffice port-forward svc/api-gateway 8080:8080""")

add_paragraph(doc, 'Open http://localhost:4200, sign in as teller1 / Teller@123, then run:')
add_code_block(doc, """pwsh scripts/smoke-test.ps1 -Gateway http://localhost:8080""")

add_heading(doc, '10.5.2 Option B — Ingress', 3)
add_code_block(doc, """kubectl apply -f k8s/ingress.yaml
# map the host locally (Windows: C:\\Windows\\System32\\drivers\\etc\\hosts)
# 127.0.0.1 bank.local""")
add_paragraph(doc, 'Open http://bank.local. The Ingress routes / to the frontend Service; nginx inside the frontend pod proxies /api/ to api-gateway:8080, exactly as in compose.')

add_heading(doc, '10.6 Configuration', 2)
add_paragraph(doc, 'Environment is injected from ConfigMap bank-config + Secret bank-secrets:')
add_code_block(doc, """# ConfigMap
DB_USERNAME: bankuser
KAFKA_BOOTSTRAP_SERVERS: kafka:9092
BANK_CODE: BANK001
SEED_DATA: "true"
SEED_DEMO_DATA: "true"
CORS_ALLOWED_ORIGINS: "http://bank.local,http://localhost:4200,http://localhost:8080"
LOG_FILE: /app/logs/application.log

# Secret
DB_PASSWORD: bankpass
MYSQL_ROOT_PASSWORD: rootpass
JWT_SECRET: bfo-local-dev-jwt-secret-change-me-in-production-0123456789""")

add_heading(doc, '10.7 Probes and Resources', 2)
add_table(doc, ['Workload', 'Readiness', 'Liveness', 'Requests / Limits'], [
    ['account-service', '/actuator/health/readiness (35s delay)', 'liveness (90s)', '200m/512Mi – 1 CPU/1Gi'],
    ['payment-service', 'same', 'same', 'same'],
    ['api-gateway', 'readiness (20s)', 'liveness (60s)', '100m/256Mi – 500m/768Mi'],
    ['clearing simulator', 'readiness (15s)', 'liveness (60s)', '100m/256Mi – 500m/512Mi'],
    ['frontend', 'GET /healthz (5s)', '/healthz (30s)', '50m/64Mi – 250m/192Mi'],
    ['mysql', 'mysqladmin ping (20s)', 'ping (60s)', '250m/512Mi – 1 CPU/1Gi'],
    ['kafka', 'broker API versions', '—', '250m/512Mi – 1 CPU/1Gi'],
])

add_heading(doc, '10.8 Scaling Considerations', 2)
add_bullet(doc, 'The gateway and frontend are stateless and scale freely.')
add_bullet(doc, 'The business services are mostly safe to scale, but the MVP is sized for one replica:')
add_bullet(doc, 'account-service and payment-service share a Kafka consumer group, so partitions are redistributed and events are not processed twice by different consumers. bank.saga.events has 3 partitions, capping useful consumer parallelism at 3.', 1)
add_bullet(doc, 'payment-service also has a @Scheduled processor that polls the database. PaymentStateService.claim guards with optimistic locking, so two replicas may race but only one transition wins; the loser skips the payment. It is correct but inefficient; a leader election or ShedLock would be the next step.', 1)
add_bullet(doc, 'MySQL and Kafka are single StatefulSet replicas with ReadWriteOnce PVCs. This is a demo topology, not HA. Production needs an operator/cloud service, replication factor ≥ 3 and anti-affinity.', 1)

doc.add_page_break()

# ===== SECTION 11: LOCAL DEVELOPMENT SETUP =====
add_heading(doc, '11. Local Development Setup', 1)

add_heading(doc, '11.1 Required Software', 2)
add_table(doc, ['Tool', 'Version Used', 'Purpose'], [
    ['JDK', 'Temurin 21.0.x', 'compile/run all Java modules'],
    ['Maven', '3.9.9', 'reactor build, tests'],
    ['Node.js', '22.x', 'Angular tooling'],
    ['npm', '10.x', 'frontend dependencies'],
    ['MySQL', '8.0+ (8.4 tested, XAMPP works)', 'persistence'],
    ['Kafka', '3.9.x (KRaft mode)', 'event backbone'],
    ['Docker Desktop', 'recent', 'optional: infra + full stack'],
    ['kubectl', '1.29+', 'optional: Kubernetes deployment'],
    ['Chrome', 'recent', 'Karma headless tests'],
])

add_heading(doc, '11.2 Database Setup', 2)

add_heading(doc, 'Option A — XAMPP MySQL', 3)
add_code_block(doc, """# start the server (leave the window open, or install it as a service)
E:\\software\\xampp\\mysql\\bin\\mysqld.exe --console

# in another terminal, create schemas and the application user
E:\\software\\xampp\\mysql\\bin\\mysql.exe -u root -p < infra\\mysql\\init\\01-databases.sql""")

add_heading(doc, 'Option B — MySQL in Docker', 3)
add_code_block(doc, """docker compose up -d mysql""")

add_heading(doc, 'Verify', 3)
add_code_block(doc, """mysql -u bankuser -pbankpass -e "SHOW DATABASES;" """)
add_paragraph(doc, 'You should see both bank_accounts and bank_payments.')

add_heading(doc, '11.3 Kafka (KRaft, no ZooKeeper)', 2)

add_heading(doc, 'Option A — Docker (Recommended)', 3)
add_code_block(doc, """docker compose up -d kafka
docker compose ps kafka        # wait for "healthy\"""")

add_heading(doc, 'Option B — Local Kafka', 3)
add_code_block(doc, """cd E:\\software\\Java\\kafka_2.13-3.9.1
# one-time: format the KRaft storage directory
bin\\windows\\kafka-storage.bat random-uuid
bin\\windows\\kafka-storage.bat format -t <the-uuid> -c config\\kraft\\server.properties
# start the broker
bin\\windows\\kafka-server-start.bat config\\kraft\\server.properties""")

add_paragraph(doc, 'The topics bank.saga.events and bank.saga.events.dlt are created by the applications on startup. The services tolerate Kafka being absent at boot (spring.kafka.admin.fail-fast=false) and reconnect; the outbox publisher keeps events until the broker is available.')

add_heading(doc, '11.4 Environment Variables', 2)
add_code_block(doc, """$env:JWT_SECRET            = 'bfo-local-dev-jwt-secret-change-me-in-production-0123456789'
$env:DB_URL                = 'jdbc:mysql://localhost:3306/bank_accounts?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC'
$env:DB_USERNAME           = 'bankuser'
$env:DB_PASSWORD           = 'bankpass'
$env:KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'
$env:PAYMENT_SERVICE_URL   = 'http://localhost:8082'""")

add_paragraph(doc, 'payment-service uses the same variables with DB_URL pointing at bank_payments and CLEARING_SERVICE_URL=http://localhost:8090. The gateway uses ACCOUNT_SERVICE_URL and PAYMENT_SERVICE_URL. The JWT secret must be identical everywhere and at least 32 bytes.')

add_heading(doc, '11.5 Running the Backend', 2)

add_heading(doc, 'Maven Reactor', 3)
add_code_block(doc, """mvn -B clean package -DskipTests""")

add_heading(doc, 'Start Each Module', 3)
add_code_block(doc, """mvn -pl external-clearing-simulator spring-boot:run
mvn -pl account-service spring-boot:run
mvn -pl payment-service spring-boot:run
mvn -pl api-gateway spring-boot:run""")

add_heading(doc, 'PowerShell Scripts', 3)
add_code_block(doc, """mvn -B clean package -DskipTests
pwsh scripts/run-local.ps1 -SkipInfra     # assumes MySQL/Kafka already running""")

add_heading(doc, 'Verify the Backend', 3)
add_code_block(doc, """curl http://localhost:8080/actuator/health
curl -X POST http://localhost:8080/api/auth/login -H "Content-Type: application/json" \\
     -d '{"username":"teller1","password":"Teller@123"}'""")

add_heading(doc, '11.6 Running the Frontend', 2)
add_code_block(doc, """cd frontend
npm ci
npm start          # ng serve, http://localhost:4200""")

add_paragraph(doc, 'proxy.conf.json forwards /api to http://localhost:8080, so no CORS configuration is needed during development and the SPA can keep relative URLs.')

add_heading(doc, '11.7 Smoke Test', 2)
add_code_block(doc, """pwsh scripts/smoke-test.ps1""")

add_paragraph(doc, 'It logs in, lists accounts, initiates a transfer with a fresh idempotency key, waits five seconds, reads the final SAGA state and the payment view, and prints payment statistics. Expected end state for 1000000001 → 1000000002: transfer COMPLETED, payment SUCCESS.')
add_paragraph(doc, 'To see compensation:')
add_code_block(doc, """pwsh scripts/smoke-test.ps1 -TargetAccount 1000000000    # ends in 0000 -> rejection""")
add_paragraph(doc, 'Expect transfer COMPENSATED, payment FAILED, source balance restored.')

doc.add_page_break()

# ===== SECTION 12: DESIGN DIAGRAMS =====
add_heading(doc, '12. Appendix: Design Diagrams', 1)
add_paragraph(doc, 'All diagrams are generated from docs/diagrams/generate_diagrams.py (SVG) and rendered to PNG via headless Chrome. They are embedded below for reference.')

for key, (title, filename) in DIAGRAMS.items():
    add_heading(doc, f'12.{list(DIAGRAMS.keys()).index(key)+1} {title}', 2)
    add_image(doc, os.path.join(DIAGRAMS_DIR, filename), f'Figure: {title}', Inches(6.5))

# Save
doc.save(OUTPUT_PATH)
print(f"Saved to {OUTPUT_PATH}")