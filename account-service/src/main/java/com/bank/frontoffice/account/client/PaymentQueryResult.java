package com.bank.frontoffice.account.client;

/**
 * Result of the optional synchronous lookup to payment-service. The UI must keep working
 * when payment-service is down, hence the explicit availability flag instead of an
 * exception bubbling to the caller.
 */
public record PaymentQueryResult(PaymentStatusView payment, boolean available, String message) {

    public static PaymentQueryResult ok(PaymentStatusView view) {
        return new PaymentQueryResult(view, true, null);
    }

    public static PaymentQueryResult notFound() {
        return new PaymentQueryResult(null, true, "No payment record yet for this transfer");
    }

    public static PaymentQueryResult unavailable(String message) {
        return new PaymentQueryResult(null, false, message);
    }
}
