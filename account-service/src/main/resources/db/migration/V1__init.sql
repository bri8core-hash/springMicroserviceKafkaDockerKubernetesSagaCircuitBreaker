-- Bank front office - account service schema (MySQL 8)
-- Flyway is the source of truth; Hibernate runs with ddl-auto=none.

CREATE TABLE customer (
    id              CHAR(36)     NOT NULL,
    customer_number VARCHAR(20)  NOT NULL,
    first_name      VARCHAR(80)  NOT NULL,
    last_name       VARCHAR(80)  NOT NULL,
    email           VARCHAR(160) NOT NULL,
    phone           VARCHAR(20)  NOT NULL,
    national_id     VARCHAR(30)  NULL,
    date_of_birth   DATE         NULL,
    address_line    VARCHAR(255) NULL,
    status          VARCHAR(20)  NOT NULL,
    created_at      DATETIME(6)  NOT NULL,
    updated_at      DATETIME(6)  NOT NULL,
    version         BIGINT       NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uk_customer_number (customer_number),
    UNIQUE KEY uk_customer_email (email),
    KEY ix_customer_last_name (last_name)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE bank_account (
    id                   CHAR(36)      NOT NULL,
    account_number       VARCHAR(20)   NOT NULL,
    customer_id          CHAR(36)      NOT NULL,
    account_type         VARCHAR(20)   NOT NULL,
    status               VARCHAR(20)   NOT NULL,
    currency             VARCHAR(3)    NOT NULL,
    balance              DECIMAL(19,2) NOT NULL,
    daily_transfer_limit DECIMAL(19,2) NOT NULL,
    created_at           DATETIME(6)   NOT NULL,
    updated_at           DATETIME(6)   NOT NULL,
    version              BIGINT        NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uk_account_number (account_number),
    KEY ix_account_customer (customer_id),
    CONSTRAINT fk_account_customer FOREIGN KEY (customer_id) REFERENCES customer (id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE account_transaction (
    id             CHAR(36)      NOT NULL,
    account_id     CHAR(36)      NOT NULL,
    account_number VARCHAR(20)   NOT NULL,
    txn_type       VARCHAR(30)   NOT NULL,
    amount         DECIMAL(19,2) NOT NULL,
    balance_after  DECIMAL(19,2) NOT NULL,
    reference      VARCHAR(40)   NOT NULL,
    description    VARCHAR(255)  NULL,
    transfer_id    CHAR(36)      NULL,
    created_at     DATETIME(6)   NOT NULL,
    updated_at     DATETIME(6)   NOT NULL,
    version        BIGINT        NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY ix_txn_account (account_number, created_at),
    KEY ix_txn_transfer (transfer_id),
    CONSTRAINT fk_txn_account FOREIGN KEY (account_id) REFERENCES bank_account (id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE transfer (
    id                    CHAR(36)      NOT NULL,
    reference             VARCHAR(40)   NOT NULL,
    source_account_id     CHAR(36)      NOT NULL,
    source_account_number VARCHAR(20)   NOT NULL,
    target_account_number VARCHAR(20)   NOT NULL,
    target_bank_code      VARCHAR(11)   NOT NULL,
    beneficiary_name      VARCHAR(140)  NOT NULL,
    amount                DECIMAL(19,2) NOT NULL,
    currency              VARCHAR(3)    NOT NULL,
    description           VARCHAR(255)  NULL,
    status                VARCHAR(20)   NOT NULL,
    failure_reason        VARCHAR(255)  NULL,
    payment_id            CHAR(36)      NULL,
    external_reference    VARCHAR(80)   NULL,
    idempotency_key       VARCHAR(80)   NULL,
    completed_at          DATETIME(6)   NULL,
    created_at            DATETIME(6)   NOT NULL,
    updated_at            DATETIME(6)   NOT NULL,
    version               BIGINT        NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uk_transfer_reference (reference),
    UNIQUE KEY uk_transfer_idempotency (idempotency_key),
    KEY ix_transfer_source (source_account_number),
    KEY ix_transfer_status (status),
    KEY ix_transfer_created (created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE outbox_event (
    id           CHAR(36)     NOT NULL,
    aggregate_id CHAR(36)     NOT NULL,
    event_type   VARCHAR(40)  NOT NULL,
    payload      TEXT         NOT NULL,
    published_at DATETIME(6)  NULL,
    attempts     INT          NOT NULL DEFAULT 0,
    last_error   VARCHAR(500) NULL,
    created_at   DATETIME(6)  NOT NULL,
    updated_at   DATETIME(6)  NOT NULL,
    version      BIGINT       NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY ix_outbox_pending (published_at, created_at),
    KEY ix_outbox_aggregate (aggregate_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE processed_event (
    event_id     CHAR(36)   NOT NULL,
    consumer     VARCHAR(60) NOT NULL,
    processed_at DATETIME(6) NOT NULL,
    PRIMARY KEY (event_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE app_user (
    id            CHAR(36)     NOT NULL,
    username      VARCHAR(80)  NOT NULL,
    password_hash VARCHAR(100) NOT NULL,
    full_name     VARCHAR(120) NOT NULL,
    role          VARCHAR(20)  NOT NULL,
    customer_id   CHAR(36)     NULL,
    enabled       BIT(1)       NOT NULL,
    last_login_at DATETIME(6)  NULL,
    created_at    DATETIME(6)  NOT NULL,
    updated_at    DATETIME(6)  NOT NULL,
    version       BIGINT       NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uk_app_user_username (username)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
