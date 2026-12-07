package com.bank.frontoffice.common.api;

/**
 * A single bean-validation failure.
 *
 * @param field         offending field name
 * @param message       validation message
 * @param rejectedValue value that failed validation (may be null)
 */
public record FieldErrorDetail(String field, String message, Object rejectedValue) {
}
