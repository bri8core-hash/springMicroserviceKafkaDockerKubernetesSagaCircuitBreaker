package com.bank.frontoffice.common.messaging;

public final class KafkaTopics {

    /** Single choreography topic for the transfer SAGA. */
    public static final String SAGA_EVENTS = "bank.saga.events";
    /** Dead letter topic populated by the Kafka error handler. */
    public static final String SAGA_EVENTS_DLT = "bank.saga.events.dlt";

    /** Kafka headers used to route without relying on the JSON payload. */
    public static final String HEADER_EVENT_TYPE = "eventType";
    public static final String HEADER_EVENT_ID = "eventId";
    public static final String HEADER_CORRELATION_ID = "correlationId";

    private KafkaTopics() {
    }
}
