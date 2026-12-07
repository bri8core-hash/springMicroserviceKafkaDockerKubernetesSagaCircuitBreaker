#!/usr/bin/env python3
"""Generate the SVG diagrams used by docs/Readme.docx (and the Markdown docs).

Rendered to PNG with headless Chrome by scripts/make-doc.ps1 (or manually):

    chrome --headless=new --force-device-scale-factor=2 \
           --screenshot=out.png --window-size=W,H file.html
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent

INK = "#10243a"
MUTED = "#54677b"
LINE = "#5b6f84"

BLUE = ("#1d4ed8", "#eaf1fe")
TEAL = ("#0f766e", "#e6faf5")
AMBER = ("#b45309", "#fff6e5")
PURPLE = ("#6d28d9", "#f3ecff")
RED = ("#b91c1c", "#fdeceb")
SLATE = ("#334155", "#eef2f7")
GREEN = ("#15803d", "#eafaf0")

FONT = "'Segoe UI','Calibri','Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Mono','Consolas','Courier New',monospace"


def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts = []
        self.markers = set()

    # ---------- primitives ----------
    def raw(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="#ffffff", stroke="none", rx=14, sw=2.0, dash=None, opacity=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" ry="{rx}" '
                 f'fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=16, weight=400, fill=INK, anchor="middle", font=FONT,
             opacity=1, italic=False):
        st = ' font-style="italic"' if italic else ""
        self.raw(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" fill-opacity="{opacity}" '
                 f'text-anchor="{anchor}"{st}>{esc(s)}</text>')

    def lines(self, x, y, items, size=14, lh=20, weight=400, fill=MUTED, anchor="middle"):
        for i, s in enumerate(items):
            self.text(x, y + i * lh, s, size=size, weight=weight, fill=fill, anchor=anchor)

    def box(self, x, y, w, h, title, subs=(), color=BLUE, title_size=20, sub_size=14,
            dash=None, fill=None, stroke=None, sw=2.0, rx=14, title_dy=0):
        stroke = stroke or color[0]
        fill = fill or color[1]
        self.rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, sw=sw, dash=dash)
        cx = x + w / 2
        title_y = y + 34 + title_dy
        self.text(cx, title_y, title, size=title_size, weight=700, fill=stroke)
        if subs:
            self.lines(cx, title_y + 24, subs, size=sub_size, lh=sub_size + 6, fill=MUTED)

    # ---------- arrows ----------
    def marker(self, color):
        mid = "ah" + color.replace("#", "")
        if mid not in self.markers:
            self.markers.add(mid)
            self.raw(f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" '
                     f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                     f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>')
        return mid

    def arrow(self, pts, color=LINE, width=2.4, dash=None, both=False, label=None,
              label_at=None, label_size=13, label_fill="#ffffff", label_lines=None):
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        mid = self.marker(color)
        start = f' marker-start="url(#{mid})"' if both else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.raw(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round"{da}'
                 f' marker-end="url(#{mid})"{start}/>')
        if label:
            by_lines = label_lines or [label]
            lx, ly = label_at if label_at else (
                (pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
            w = max(len(s) for s in by_lines) * label_size * 0.55 + 16
            h = len(by_lines) * (label_size + 4) + 8
            self.rect(lx - w / 2, ly - h / 2, w, h, fill=label_fill, stroke="none", rx=6, sw=0, opacity=0.95)
            for i, s in enumerate(by_lines):
                self.text(lx, ly + (i - (len(by_lines) - 1) / 2) * (label_size + 4) + label_size * 0.36,
                          s, size=label_size, fill=color, weight=600)

    def self_arrow(self, x, y, lines, color=LINE, label_size=13, width=2.4, dash=None):
        self.raw(f'<path d="M {x+4} {y} L {x+72} {y} L {x+72} {y+40} L {x+14} {y+40}" '
                 f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"'
                 f'{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}'
                 f' marker-end="url(#{self.marker(color)})"/>')
        for i, s in enumerate(lines):
            self.text(x + 84, y + 8 + i * (label_size + 4), s, size=label_size, anchor="start",
                      fill=color, weight=600)

    def title_block(self, x, y, w, text, color):
        self.rect(x, y, w, 52, fill=color[0], stroke=color[0], rx=12, sw=0)
        self.text(x + 22, y + 33, text, size=19, weight=700, fill="#ffffff", anchor="start")

    def render(self):
        defs = "".join(
            f'<marker id="{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" '
            f'fill="#{m[2:]}"/></marker>' for m in self.markers)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">'
                f'<defs>{defs}</defs>'
                f'<rect width="100%" height="100%" fill="#ffffff"/>'
                + "".join(self.parts) + "</svg>")


def write(name, svg):
    svg_path = OUT / f"{name}.svg"
    svg_path.write_text(svg.render(), encoding="utf-8")
    html = (f'<!doctype html><html><head><meta charset="utf-8">'
            f'<style>html,body{{margin:0;padding:0;background:#fff}}svg{{display:block}}</style>'
            f'</head><body>{svg.render()}</body></html>')
    (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print(f"wrote {svg_path.name} ({svg.w}x{svg.h})")


# ---------------------------------------------------------------- figure 1
def architecture():
    s = Svg(1580, 1000)
    s.rect(300, 100, 1100, 720, fill="#fbfdff", stroke="#9db4cc", rx=22, sw=2, dash="10 8")
    s.text(322, 138, "Bank front-office platform (this repository)", size=16, weight=700,
           fill="#748aa1", anchor="start")

    s.box(40, 330, 190, 84, "Branch user", ["teller, manager, admin"], SLATE, title_size=18, sub_size=13)
    s.box(40, 470, 210, 130, "Angular 19 SPA", ["standalone components", "JWT session", ":4200 dev / :80 container"],
          PURPLE, title_size=18, sub_size=13)
    s.box(330, 415, 250, 150, "api-gateway :8080",
          ["Spring Cloud Gateway", "JWT resource server", "routing + correlation id"], BLUE, title_size=19)

    s.box(720, 160, 280, 180, "account-service :8081",
          ["customers · accounts", "transfers · ledger", "JWT issuer", "SAGA: debit / compensate"], TEAL, title_size=19)
    s.box(720, 560, 280, 180, "payment-service :8082",
          ["clearing participant", "retries · backoff", "payment queries", "statistics"], TEAL, title_size=19)

    s.box(1120, 165, 240, 120, "MySQL 8.4", ["bank_accounts", "Flyway · CHAR(36) UUIDs"], AMBER, title_size=18)
    s.box(1120, 585, 240, 120, "MySQL 8.4", ["bank_payments", "outbox + inbox tables"], AMBER, title_size=18)
    s.box(1120, 400, 240, 150, "Apache Kafka 3.9", ["KRaft, 3 partitions", "bank.saga.events", "bank.saga.events.dlt"],
          RED, title_size=18)
    s.box(1080, 845, 260, 110, "external clearing", ["simulator :8090", "deterministic chaos hooks"],
          SLATE, title_size=18, dash="8 6", fill="#f8fafc")

    s.arrow([(135, 414), (135, 470)], label="HTTP", label_at=(135, 442), label_size=12)
    s.arrow([(250, 540), (330, 500)], label="HTTPS JSON", label_at=(288, 535), label_size=12,
            label_lines=["HTTPS JSON", "Bearer JWT"])
    s.arrow([(580, 455), (720, 300)], label="/api/**", label_at=(648, 360), label_lines=["REST /api/**"])
    s.arrow([(580, 535), (720, 660)], label="/api/payments", label_at=(648, 615), label_lines=["REST /api/payments"])

    s.arrow([(1000, 240), (1120, 215)], label="JPA", label_at=(1060, 215), label_size=12)
    s.arrow([(1000, 320), (1120, 440)], label="events", label_at=(1060, 372), label_lines=["outbox", "listener"])
    s.arrow([(1000, 640), (1120, 540)], label="events", label_at=(1060, 600), label_lines=["outbox", "listener"])
    s.arrow([(1000, 665), (1120, 655)], label="JPA", label_at=(1060, 645), label_size=12)

    s.arrow([(860, 740), (860, 900), (1080, 900)], color=SLATE[0],
            label="Feign + circuit breaker", label_at=(950, 872), label_size=12)

    s.text(790, 982, "Compensation path: payment failure ⇒ PAYMENT_FAILED event ⇒ account-service credits the source account back",
           size=13.5, fill=MUTED, italic=True)
    write("architecture", s)


# ---------------------------------------------------------------- figure 2
def components():
    s = Svg(1720, 1090)

    # panel A
    s.rect(40, 30, 800, 940, fill="#fbfdff", stroke="#9db4cc", rx=22, sw=2)
    s.title_block(60, 50, 760, "account-service :8081 — system of record for money movement", TEAL)

    x, w = 80, 720
    rows = [
        (130, 64, "REST API", "Customer · Account · Transfer · Auth · Admin controllers", BLUE),
        (216, 62, "Security", "JWT resource server · role checks · CORS · shared error contract", BLUE),
        (300, 56, "CustomerService · AccountService", "CRUD, deposits/withdrawals, ledger entries", TEAL),
        (368, 58, "TransferService", "debit + ledger + outbox written in one local transaction", TEAL),
        (438, 58, "TransferSagaService", "PAYMENT_COMPLETED ⇒ complete · PAYMENT_FAILED ⇒ compensate", TEAL),
        (508, 52, "JwtTokenService", "HS256, issuer bank-auth, roles claim", TEAL),
        (580, 64, "SagaEventListener", "@KafkaListener · inbox dedupe · status-guarded transitions · DLT", RED),
        (664, 58, "OutboxPublisher", "scheduled poll of outbox_event ⇒ Kafka, idempotent producer", RED),
        (742, 58, "Repositories (7)", "Spring Data JPA ⇒ MySQL bank_accounts", AMBER),
        (820, 58, "PaymentQueryClient", "Feign + Resilience4j CB paymentQuery for /transfers/{id}/payment", PURPLE),
    ]
    for (y, h, title, sub, color) in rows:
        s.rect(x, y, w, h, fill=color[1], stroke=color[0], rx=10, sw=1.8)
        s.text(x + 18, y + 24, title, size=15.5, weight=700, fill=color[0], anchor="start")
        s.text(x + 18, y + 45, sub, size=12.5, fill=MUTED, anchor="start")
    for y1, y2 in ((194, 216), (278, 300), (356, 368), (426, 438), (496, 508), (560, 580),
                   (644, 664), (722, 742), (800, 820)):
        s.arrow([(x + w / 2, y1), (x + w / 2, y2)], color="#94a3b8", width=1.8)

    # panel B
    s.rect(880, 30, 800, 940, fill="#fbfdff", stroke="#9db4cc", rx=22, sw=2)
    s.title_block(900, 50, 760, "payment-service :8082 — clearing participant", TEAL)
    bx = 920
    brows = [
        (130, 64, "REST API", "Payment · PaymentQuery · Statistics controllers", BLUE),
        (216, 62, "Security", "JWT resource server · TELLER / MANAGER / ADMIN", BLUE),
        (300, 58, "PaymentCommandService", "FUNDS_DEBITED ⇒ one payment per transfer (inbox dedupe)", TEAL),
        (368, 58, "PaymentStateService", "attempts · backoff · success/failure outbox · stuck recovery", TEAL),
        (438, 58, "PaymentProcessor", "@Scheduled poll every 2 s, claims PENDING rows", TEAL),
        (508, 58, "ClearingGateway", "Feign + CB clearingService + retry (503/504 only)", PURPLE),
        (580, 64, "SagaEventListener", "@KafkaListener · inbox dedupe · DLT", RED),
        (664, 58, "OutboxPublisher", "scheduled poll ⇒ Kafka", RED),
        (742, 58, "Repositories (3)", "payment · outbox_event · processed_event ⇒ bank_payments", AMBER),
        (820, 58, "StatisticsService", "counts by status for the dashboard", TEAL),
    ]
    for (y, h, title, sub, color) in brows:
        s.rect(bx, y, w, h, fill=color[1], stroke=color[0], rx=10, sw=1.8)
        s.text(bx + 18, y + 24, title, size=15.5, weight=700, fill=color[0], anchor="start")
        s.text(bx + 18, y + 45, sub, size=12.5, fill=MUTED, anchor="start")
    for y1, y2 in ((194, 216), (278, 300), (358, 368), (426, 438), (496, 508), (560, 580),
                   (644, 664), (722, 742), (800, 820)):
        s.arrow([(bx + w / 2, y1), (bx + w / 2, y2)], color="#94a3b8", width=1.8)

    # kafka band
    s.rect(300, 990, 1120, 72, fill=RED[1], stroke=RED[0], rx=14, sw=2)
    s.text(860, 1022, "Kafka  bank.saga.events  ·  3 partitions  ·  key = transferId  ·  DLT bank.saga.events.dlt",
           size=16.5, weight=700, fill=RED[0])
    s.text(860, 1045, "outbox publisher ⇒ topic      consumer groups: account-service, payment-service      inbox dedupe by event_id",
           size=12.5, fill=MUTED)
    s.arrow([(480, 950), (560, 990)], color=RED[0], both=True, width=2)
    s.arrow([(1280, 950), (1180, 990)], color=RED[0], both=True, width=2)
    write("components", s)


# ---------------------------------------------------------------- figure 3
def sequence():
    s = Svg(1700, 1380)
    lifes = [
        (150, "Branch user", "Angular SPA", PURPLE),
        (420, "api-gateway", ":8080", BLUE),
        (730, "account-service", ":8081", TEAL),
        (1020, "Kafka", "bank.saga.events", RED),
        (1300, "payment-service", ":8082", TEAL),
        (1570, "clearing house", "simulator :8090", SLATE),
    ]
    top, head_h, bottom = 40, 74, 1290
    for x, title, sub, color in lifes:
        s.rect(x - 120, top, 240, head_h, fill=color[1], stroke=color[0], rx=10, sw=2)
        s.text(x, top + 30, title, size=17, weight=700, fill=color[0])
        s.text(x, top + 52, sub, size=12.5, fill=MUTED)
        s.raw(f'<line x1="{x}" y1="{top+head_h}" x2="{x}" y2="{bottom}" stroke="#9db4cc" '
              f'stroke-width="1.6" stroke-dasharray="6 7"/>')

    def msg(y, x1, x2, label, color=LINE, dash=None, lines=None, size=12.5, dy=-8):
        s.arrow([(x1, y), (x2, y)], color=color, dash=dash, label=label,
                label_at=((x1 + x2) / 2, y + dy), label_size=size, label_lines=lines)

    msg(168, 150, 420, "POST /api/transfers", lines=["POST /api/transfers", "Idempotency-Key"])
    msg(214, 420, 730, "forward + JWT claims", lines=["forward + JWT claims", "X-Correlation-Id"])
    s.self_arrow(730, 250, ["TX: debit source account,", "transfer = DEBITED + outbox"], color=TEAL[0])
    msg(330, 730, 420, "201 Created", lines=["201 Created", "{ status: DEBITED }"], dash="7 6")
    msg(372, 420, 150, "201 Created", dash="7 6")
    msg(438, 730, 1020, "FUNDS_DEBITED", lines=["FUNDS_DEBITED", "(outbox poller)"])
    msg(484, 1020, 1300, "deliver", lines=["deliver · inbox dedupe"])
    s.self_arrow(1300, 516, ["payment row PENDING,", "attempts = 0"], color=TEAL[0])
    msg(606, 1300, 1570, "POST /payments", lines=["POST /payments", "Feign · CB · Idempotency-Key"], size=12,
        dy=-14)
    msg(660, 1570, 1300, "200 ACCEPTED", lines=["200 ACCEPTED", "external ref CLR-…"], dash="7 6", size=12)
    msg(716, 1300, 1020, "PAYMENT_COMPLETED", lines=["PAYMENT_COMPLETED", "(outbox poller)"])
    msg(762, 1020, 730, "deliver", lines=["deliver · inbox dedupe"])
    s.self_arrow(730, 794, ["TX: transfer = COMPLETED,", "credit internal target account"], color=GREEN[0])
    msg(872, 150, 420, "GET /api/transfers/{id}", lines=["GET /api/transfers/{id}", "(poll)"], size=12)
    msg(914, 420, 150, "200 COMPLETED", dash="7 6")

    # divider
    s.raw('<line x1="70" y1="966" x2="1630" y2="966" stroke="#e3b4b4" stroke-width="1.6" stroke-dasharray="8 8"/>')
    s.text(850, 952, "compensation path — business rejection (422) or retries exhausted (503/504)",
           size=15, weight=700, fill=RED[0])

    msg(1002, 1570, 1300, "422 REJECTED", lines=["422 REJECTED / 504 timeout"], color=RED[0], dash="7 6", size=12)
    s.self_arrow(1300, 1030, ["payment = FAILED", "(≤ 3 attempts, backoff 2 s)"], color=RED[0])
    msg(1112, 1300, 1020, "PAYMENT_FAILED", color=RED[0])
    msg(1154, 1020, 730, "deliver", lines=["deliver · inbox dedupe"], color=RED[0])
    s.self_arrow(730, 1186, ["TX: COMPENSATING ⇒ credit", "source ⇒ COMPENSATED"], color=RED[0])
    msg(1262, 420, 150, "200 COMPENSATED", lines=["200 COMPENSATED", "source balance restored"], color=RED[0],
        dash="7 6")

    s.rect(70, 1300, 1560, 62, fill="#f6f9fc", stroke="#c7d6e5", rx=10, sw=1.4)
    s.text(850, 1326, "Every step is idempotent: transferId is the Kafka key, event_id is the inbox primary key, and state transitions are guarded by status + optimistic locking.",
           size=13, fill=MUTED)
    s.text(850, 1348, "Business rejections are never retried; transient clearing failures are retried with exponential backoff until PAYMENT_FAILED is emitted.",
           size=13, fill=MUTED)
    write("saga-sequence", s)


# ---------------------------------------------------------------- figure 4
def statemachine():
    s = Svg(1500, 640)
    s.text(60, 52, "", size=1)
    W, H = 210, 84
    drops = [
        (90, 140, "INITIATED", "request validated", SLATE),
        (430, 140, "DEBITED", "funds reserved · FUNDS_DEBITED", TEAL),
        (830, 140, "COMPLETED", "terminal · target credited", GREEN),
        (430, 360, "COMPENSATING", "PENDING ⇒ credit back", AMBER),
        (830, 360, "COMPENSATED", "terminal · source restored", RED),
        (90, 360, "FAILED", "terminal · debit rejected", RED),
    ]
    for x, y, title, sub, color in drops:
        s.box(x, y, W, H, title, [sub], color, title_size=19, sub_size=12.5)

    s.arrow([(300, 182), (430, 182)], label="debit OK", label_at=(365, 160), label_size=12)
    s.arrow([(640, 182), (830, 182)], label="PAYMENT_COMPLETED", label_at=(735, 160), label_size=12)
    s.arrow([(535, 224), (535, 360)], label="PAYMENT_FAILED", label_at=(535, 292), label_size=12)
    s.arrow([(640, 402), (830, 402)], label="credit OK", label_at=(735, 380), label_size=12)
    s.arrow([(195, 224), (195, 360)], label="debit rejected", label_at=(195, 292), label_size=12)

    s.text(750, 500, "Duplicate and late events are ignored: a transition only succeeds from the expected source status,",
           size=13.5, fill=MUTED)
    s.text(750, 524, "and @Version optimistic locking makes concurrent consumers lose the race safely.",
           size=13.5, fill=MUTED)
    s.text(750, 570, "Persisted on transfer.status (VARCHAR enum). Kafka key = transferId keeps the saga on one partition.",
           size=13, fill=MUTED, italic=True)
    s.text(750, 600, "A frozen source account cannot block compensation — BankAccount.credit() deliberately ignores account status.",
           size=13, fill=MUTED, italic=True)
    write("transfer-states", s)


# ---------------------------------------------------------------- figure 5
def deployment():
    s = Svg(1660, 940)
    s.box(40, 100, 210, 96, "Branch user", ["browser", "http://localhost:4200"], PURPLE,
          title_size=18, sub_size=13)
    s.rect(310, 40, 1270, 840, fill="#fbfdff", stroke="#9db4cc", rx=22, sw=2, dash="10 8")
    s.text(334, 78, "Docker host — docker compose up  (or a Kubernetes node with k8s/*.yaml)",
           size=16, weight=700, fill="#748aa1", anchor="start")

    s.box(350, 110, 270, 120, "frontend :4200", ["nginx :80", "Angular bundle", "proxy /api → gateway"], PURPLE,
          title_size=18, sub_size=12.5)
    s.box(700, 110, 250, 120, "api-gateway :8080", ["Spring Cloud Gateway", "JWT validation"], BLUE,
          title_size=18, sub_size=12.5)
    s.box(1030, 110, 250, 120, "external clearing", ["simulator :8090", "deterministic hooks"], SLATE,
          title_size=18, sub_size=12.5, dash="7 5")

    s.box(350, 310, 270, 130, "account-service :8081", ["SAGA participant", "JWT issuer"], TEAL,
          title_size=18, sub_size=12.5)
    s.box(720, 310, 270, 130, "payment-service :8082", ["clearing participant", "retries + CB"], TEAL,
          title_size=18, sub_size=12.5)

    s.box(350, 520, 270, 110, "MySQL 8.4", ["bank_accounts", "volume mysql-data"], AMBER,
          title_size=18, sub_size=12.5)
    s.box(720, 520, 270, 110, "MySQL 8.4", ["bank_payments", "shared mysql instance"], AMBER,
          title_size=18, sub_size=12.5)
    s.box(660, 710, 350, 140, "Apache Kafka 3.9 (KRaft)", ["bank.saga.events · 3 partitions", "DLT · volume kafka-data"],
          RED, title_size=18, sub_size=12.5)

    s.arrow([(250, 148), (350, 158)], label="HTTP", label_at=(300, 134), label_size=12)
    s.arrow([(620, 170), (700, 170)], label="/api", label_at=(660, 152), label_size=12)
    s.arrow([(825, 230), (600, 310)], label="accounts", label_at=(700, 262), label_lines=["/api/auth", "/api/accounts", "/api/transfers"], label_size=11)
    s.arrow([(910, 230), (860, 310)], label="payments", label_at=(930, 272), label_lines=["/api/payments"], label_size=11)
    s.arrow([(485, 440), (485, 520)], label="JPA", label_at=(485, 480), label_size=12)
    s.arrow([(855, 440), (855, 520)], label="JPA", label_at=(855, 480), label_size=12)
    s.arrow([(560, 630), (700, 710)], label="events", label_at=(610, 668), label_lines=["outbox / listener"], label_size=11)
    s.arrow([(790, 630), (800, 710)], label="events", label_at=(850, 668), label_lines=["outbox / listener"], label_size=11)
    s.arrow([(990, 380), (1030, 200)], label="Feign", label_at=(1070, 330), label_lines=["Feign + CB"], label_size=11)

    s.text(945, 900, "Host ports: 4200 (UI) · 8080 (gateway) · 8081 · 8082 · 8090 · 3306 · 9092      "
                     "All service URLs are environment variables — no service registry is required.",
           size=13, fill=MUTED)
    write("deployment", s)


# ---------------------------------------------------------------- figure 6
def business_flow():
    """Swim-lane business flow diagram showing end-to-end transfer processing."""
    s = Svg(1800, 1600)
    
    # Swim lane definitions
    lanes = [
        (40, "Branch User\n(Teller/Manager)", PURPLE),
        (300, "Angular SPA\n(Frontend)", PURPLE),
        (580, "API Gateway\n:8080", BLUE),
        (860, "Account Service\n:8081", TEAL),
        (1140, "Kafka\nbank.saga.events", RED),
        (1420, "Payment Service\n:8082", TEAL),
        (1700, "External Clearing\nSimulator :8090", SLATE),
    ]
    
    lane_w = 240
    lane_gap = 20
    top_y = 80
    bottom_y = 1480
    
    # Draw swim lane backgrounds and headers
    for i, (x, title, color) in enumerate(lanes):
        # Lane background
        s.rect(x, top_y, lane_w, bottom_y - top_y, fill=color[1], stroke=color[0], rx=0, sw=1.5, opacity=0.15)
        # Lane header
        s.rect(x, 20, lane_w, 50, fill=color[0], stroke=color[0], rx=8, sw=0)
        s.text(x + lane_w/2, 50, title, size=14, weight=700, fill="#ffffff")
        # Vertical lane separator line
        if i < len(lanes) - 1:
            s.raw(f'<line x1="{x + lane_w + lane_gap/2}" y1="{top_y}" x2="{x + lane_w + lane_gap/2}" y2="{bottom_y}" '
                  f'stroke="{color[0]}" stroke-width="1.5" stroke-dasharray="8 6" opacity="0.3"/>')
    
    # Lifelines (dashed lines down each lane)
    for x, title, color in lanes:
        cx = x + lane_w / 2
        s.raw(f'<line x1="{cx}" y1="{top_y}" x2="{cx}" y2="{bottom_y}" stroke="{color[0]}" '
              f'stroke-width="1.2" stroke-dasharray="6 8" opacity="0.5"/>')
    
    # Helper for messages between lanes
    def msg(y, from_idx, to_idx, label, color=LINE, dash=None, lines=None, size=11, dy=-6, bold=False):
        x1 = lanes[from_idx][0] + lane_w
        x2 = lanes[to_idx][0]
        if from_idx > to_idx:
            x1 = lanes[from_idx][0]
            x2 = lanes[to_idx][0] + lane_w
        s.arrow([(x1, y), (x2, y)], color=color, dash=dash, label=label,
                label_at=((x1 + x2) / 2, y + dy), label_size=size, label_lines=lines)
    
    def local_action(y, lane_idx, lines, color=None):
        """Draw a local processing box within a lane."""
        x = lanes[lane_idx][0] + 10
        w = lane_w - 20
        c = color or lanes[lane_idx][2][0]
        # Calculate box height based on lines
        h = 20 + len(lines) * 18
        s.rect(x, y - h/2, w, h, fill=lanes[lane_idx][2][1], stroke=c, rx=8, sw=1.5)
        for i, line in enumerate(lines):
            s.text(x + w/2, y - h/2 + 18 + i * 18, line, size=10, weight=600, fill=c, anchor="middle")
    
    # ========== BUSINESS FLOW STEPS ==========
    y = 120
    step = 0
    
    # Step 1: User initiates transfer
    step += 1
    s.text(lanes[0][0] + lane_w/2, y - 30, f"Step {step}: Transfer Initiation", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 0, ["Select source/target accounts", "Enter amount, beneficiary", "Click 'Initiate Transfer'"], PURPLE[0])
    y += 60
    msg(y, 0, 1, "POST /api/transfers\n{amount, source, target, beneficiary, idempotencyKey}", PURPLE[0], lines=["HTTP POST", "Idempotency-Key header"])
    y += 50
    
    # Step 2: Frontend validates & sends
    step += 1
    s.text(lanes[1][0] + lane_w/2, y - 30, f"Step {step}: Frontend Processing", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 1, ["Validate form data", "Attach JWT from storage", "Send via HTTP interceptor"], PURPLE[0])
    y += 60
    msg(y, 1, 2, "Forward request\nAuthorization: Bearer <jwt>\nX-Correlation-Id: <uuid>", BLUE[0], lines=["Proxy /api/**", "Add correlation ID"])
    y += 50
    
    # Step 3: Gateway validates JWT & routes
    step += 1
    s.text(lanes[2][0] + lane_w/2, y - 30, f"Step {step}: Gateway Security & Routing", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 2, ["Validate JWT signature & expiry", "Extract roles (TELLER/MANAGER/ADMIN)", "Route to account-service:8081"], BLUE[0])
    y += 60
    msg(y, 2, 3, "POST /api/transfers\nAuthorization + X-Correlation-Id", TEAL[0], lines=["Route to account-service", "Preserve headers"])
    y += 50
    
    # Step 4: Account Service - Local Transaction
    step += 1
    s.text(lanes[3][0] + lane_w/2, y - 30, f"Step {step}: Account Service - Debit & Outbox", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 3, [
        "1. Lock source account (SELECT FOR UPDATE)",
        "2. Validate: status=ACTIVE, currency, daily limit, balance",
        "3. Debit account (balance -= amount)",
        "4. Create ledger entry (TRANSFER_DEBIT)",
        "5. Create Transfer (status=DEBITED)",
        "6. Append FUNDS_DEBITED to outbox_event",
        "7. Commit local transaction"
    ], TEAL[0])
    y += 120
    msg(y, 3, 2, "201 Created\n{transferId, reference, status: DEBITED}", TEAL[0], dash="7 6", lines=["Response to gateway"])
    y += 50
    msg(y, 2, 1, "201 Created", TEAL[0], dash="7 6")
    y += 40
    msg(y, 1, 0, "201 Created\n{status: DEBITED}", TEAL[0], dash="7 6")
    y += 50
    
    # Step 5: Outbox Publisher → Kafka
    step += 1
    s.text(lanes[3][0] + lane_w/2, y - 30, f"Step {step}: Async Event Publishing", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 3, [
        "OutboxPublisher polls unpublished events",
        "Send FUNDS_DEBITED to bank.saga.events",
        "Key = transferId (ensures ordering)",
        "Headers: eventType, eventId, correlationId",
        "Mark event published_at"
    ], RED[0])
    y += 80
    msg(y, 3, 4, "FUNDS_DEBITED event\n{transferId, sourceAccount, targetAccount, amount, beneficiary, ...}", RED[0], lines=["Kafka produce", "At-least-once"])
    y += 50
    
    # Step 6: Payment Service consumes
    step += 1
    s.text(lanes[5][0] + lane_w/2, y - 30, f"Step {step}: Payment Service - Create Payment", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 5, [
        "FundsDebitedListener consumes event",
        "Inbox dedupe: check processed_event PK",
        "Create Payment (status=PENDING, attempts=0)",
        "Insert inbox row (event_id + consumer)",
        "Commit local transaction"
    ], TEAL[0])
    y += 90
    msg(y, 4, 5, "Deliver event\n(inbox dedupe)", RED[0])
    y += 50
    
    # Step 7: Payment Processor scheduled
    step += 1
    s.text(lanes[5][0] + lane_w/2, y - 30, f"Step {step}: Payment Processing Loop", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 5, [
        "PaymentProcessor @Scheduled (every 2s)",
        "Claim PENDING → PROCESSING (optimistic lock)",
        "Call ClearingGateway.submit() with Feign",
        "Resilience4j: Circuit Breaker + Retry",
        "Idempotency-Key = paymentId"
    ], TEAL[0])
    y += 90
    msg(y, 5, 6, "POST /api/v1/clearing/payments\n{amount, beneficiary, idempotencyKey}", SLATE[0], lines=["Feign HTTP", "Circuit Breaker"])
    y += 50
    
    # Step 8: Clearing Simulator responds
    step += 1
    s.text(lanes[6][0] + lane_w/2, y - 30, f"Step {step}: Clearing House Response", size=14, weight=700, fill=INK, anchor="middle")
    local_action(y, 6, [
        "Validate Idempotency-Key (prevent double-charge)",
        "Deterministic hooks:",
        "  • account ending in 0000 → 422 REJECTED",
        "  • beneficiary 'TIMEOUT Corp' → 504",
        "  • else → 200 ACCEPTED + CLR-XXXX ref",
        "Return response"
    ], SLATE[0])
    y += 90
    msg(y, 6, 5, "200 ACCEPTED / 422 / 504\n{clearingReference}", SLATE[0], dash="7 6", lines=["Clearing response"])
    y += 50
    
    # Step 9a: Success path
    step += 1
    s.text(lanes[5][0] + lane_w/2, y - 30, f"Step {step}a: Success Path (200 ACCEPTED)", size=14, weight=700, fill=GREEN[0], anchor="middle")
    local_action(y, 5, [
        "PaymentProcessingService: SUCCESS",
        "PaymentStateService.markSuccess():",
        "  • status = SUCCESS",
        "  • store external_reference",
        "  • outbox PAYMENT_COMPLETED",
        "  • Commit local TX"
    ], GREEN[0])
    y += 90
    msg(y, 5, 4, "PAYMENT_COMPLETED event\n{paymentId, externalReference, amount}", RED[0], lines=["Outbox → Kafka"])
    y += 50
    msg(y, 4, 3, "Deliver event\n(inbox dedupe)", RED[0])
    y += 50
    local_action(y, 3, [
        "AccountSagaListener: PAYMENT_COMPLETED",
        "Inbox dedupe + status guard (only DEBITED)",
        "If internal target (same bank):",
        "  • Credit target account",
        "  • Ledger TRANSFER_CREDIT",
        "Transfer.status = COMPLETED",
        "Outbox TRANSFER_COMPLETED",
        "Commit local TX"
    ], GREEN[0])
    y += 100
    
    # Step 9b: Compensation path
    y += 20
    s.raw('<line x1="70" y1="' + str(y) + '" x2="1730" y2="' + str(y) + '" stroke="#e3b4b4" stroke-width="1.5" stroke-dasharray="8 8"/>')
    s.text(900, y + 10, "COMPENSATION PATH — Business Rejection (422) or Timeout Exhausted (503×3)", 
           size=14, weight=700, fill=RED[0], anchor="middle")
    y += 40
    
    step += 1
    s.text(lanes[6][0] + lane_w/2, y - 20, f"Step {step}b: Clearing Rejects (422/504)", size=13, weight=700, fill=RED[0], anchor="middle")
    local_action(y, 6, [
        "422 REJECTED (invalid beneficiary) OR",
        "504 timeout → Retry (max 3 attempts)",
        "Exponential backoff: 2s, 4s, 8s",
        "Circuit Breaker opens after 50% failures"
    ], RED[0])
    y += 80
    msg(y, 6, 5, "422 REJECTED / 504 timeout", RED[0], dash="7 6")
    y += 50
    local_action(y, 5, [
        "PaymentProcessingService: FAILED",
        "PaymentStateService.markFailed():",
        "  • status = FAILED",
        "  • failure_reason = 'Beneficiary invalid' / 'Timeout'",
        "  • outbox PAYMENT_FAILED",
        "  • Commit local TX"
    ], RED[0])
    y += 80
    msg(y, 5, 4, "PAYMENT_FAILED event\n{paymentId, reason, retryable=false}", RED[0], lines=["Outbox → Kafka"])
    y += 50
    msg(y, 4, 3, "Deliver event\n(inbox dedupe)", RED[0])
    y += 50
    local_action(y, 3, [
        "AccountSagaListener: PAYMENT_FAILED",
        "Inbox dedupe + status guard (only DEBITED)",
        "Transfer.status = COMPENSATING",
        "Credit SOURCE account (ignores frozen status)",
        "Ledger REVERSAL_CREDIT",
        "Transfer.status = COMPENSATED",
        "Outbox TRANSFER_COMPENSATED",
        "Commit local TX — balance restored!"
    ], RED[0])
    y += 110
    
    # UI Polling
    s.text(lanes[1][0] + lane_w/2, y - 20, "UI Polling: GET /api/transfers/{id} → COMPLETED or COMPENSATED", 
           size=12, weight=600, fill=MUTED, anchor="middle")
    s.text(lanes[1][0] + lane_w/2, y + 15, "Payment View: GET /api/transfers/{id}/payment (degrades gracefully if payment-service down)", 
           size=11, fill=MUTED, anchor="middle", italic=True)
    
    # Key principles box
    y += 60
    s.rect(80, y, 1640, 80, fill="#f6f9fc", stroke="#c7d6e5", rx=12, sw=1.5)
    s.text(900, y + 25, "KEY PRINCIPLES", size=14, weight=700, fill=INK, anchor="middle")
    s.text(900, y + 50, "• Every step is idempotent: Idempotency-Key (HTTP), event_id PK (Kafka inbox), status guards (state machine)  •  No distributed transactions: local TX + async events + explicit compensation  •  Kafka key = transferId keeps saga on one partition for ordering  •  Circuit Breaker + Retry + Backoff prevent cascade failures  •  Frozen accounts cannot block compensation — credit() ignores status", 
           size=11, fill=MUTED, anchor="middle")
    
    write("business-flow", s)


if __name__ == "__main__":
    architecture()
    components()
    sequence()
    statemachine()
    deployment()
    business_flow()

