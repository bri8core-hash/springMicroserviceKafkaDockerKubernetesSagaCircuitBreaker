-- Bank front office - payment service schema (MySQL 8)

CREATE TABLE payment (
    id                     CHAR(36)      NOT NULL,
    transfer_id            CHAR(36)      NOT NULL,
    transfer_reference     VARCHAR(40)   NOT NULL,
    source_account_number  VARCHAR(20)   NOT NULL,
    target_account_number  VARCHAR(20)   NOT NULL,
    target_bank_code       VARCHAR(11)   NOT NULL,
    beneficiary_name       VARCHAR(140)  NOT NULL,
    amount                 DECIMAL(19,2) NOT NULL,
    currency               VARCHAR(3)    NOT NULL,
    status                 VARCHAR(20)   NOT NULL,
    attempts               INT           NOT NULL DEFAULT 0,
    next_attempt_at        DATETIME(6)   NULL,
    external_reference     VARCHAR(80)   NULL,
    failure_reason         VARCHAR(255)  NULL,
    processed_at           DATETIME(6)   NULL,
    created_at             DATETIME(6)   NOT NULL,
    updated_at             DATETIME(6)   NOT NULL,
    version                BIGINT        NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uk_payment_transfer (transfer_id),
    KEY ix_payment_status (status),
    KEY ix_payment_due (status, next_attempt_at)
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
    KEY ix_outbox_pending (published_at, created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE processed_event (
    event_id     CHAR(36)   NOT NULL,
    consumer     VARCHAR(60) NOT NULL,
    processed_at DATETIME(6) NOT NULL,
    PRIMARY KEY (event_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
