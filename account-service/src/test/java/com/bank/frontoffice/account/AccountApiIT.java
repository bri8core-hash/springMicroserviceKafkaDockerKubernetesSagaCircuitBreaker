package com.bank.frontoffice.account;

import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.OutboxEventRepository;
import com.bank.frontoffice.common.api.ApiError;
import com.bank.frontoffice.common.api.LoginResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.test.context.ActiveProfiles;

import java.math.BigDecimal;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * End-to-end HTTP test of account-service: real Spring context, H2 database, security
 * filters and JWT issuing. Kafka listeners and the outbox publisher are disabled, so the
 * test is deterministic and needs no broker.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("test")
class AccountApiIT {

    @Autowired
    private TestRestTemplate rest;

    @Autowired
    private BankAccountRepository accountRepository;

    @Autowired
    private OutboxEventRepository outboxEventRepository;

    @LocalServerPort
    private int port;

    @BeforeEach
    void configureHttpClient() {
        // JDK client avoids HttpURLConnection's "cannot retry due to server authentication, in streaming mode".
        rest = new TestRestTemplate(new RestTemplateBuilder()
                .rootUri("http://localhost:" + port)
                .requestFactory(JdkClientHttpRequestFactory.class));
    }

    @Test
    void unauthenticatedRequestReturnsSharedErrorContract() {
        ResponseEntity<ApiError> response = rest.getForEntity("/api/accounts", ApiError.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().code()).isEqualTo("UNAUTHENTICATED");
        assertThat(response.getHeaders().getFirst("X-Correlation-Id")).isNotBlank();
    }

    @Test
    void loginWithSeededUserReturnsToken() {
        ResponseEntity<LoginResponse> response = rest.postForEntity("/api/auth/login",
                new HttpEntity<>(Map.of("username", "teller1", "password", "Teller@123"), jsonHeaders()),
                LoginResponse.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().accessToken()).isNotBlank();
        assertThat(response.getBody().roles()).containsExactly("TELLER");
    }

    @Test
    void loginWithWrongPasswordIsRejected() {
        ResponseEntity<String> response = rest.getRestTemplate().postForEntity("/api/auth/login",
                new HttpEntity<>(Map.of("username", "teller1", "password", "nope"), jsonHeaders()),
                String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
        assertThat(response.getBody()).contains("INVALID_CREDENTIALS");
    }

    @Test
    void createCustomerOpenAccountDepositAndTransfer() {
        String token = login("teller1", "Teller@123");

        // create a customer
        ResponseEntity<Map> customer = exchange("/api/customers", HttpMethod.POST,
                Map.of("firstName", "Integration", "lastName", "Tester",
                        "email", "integration.tester@example.com",
                        "phone", "+91 90000 00001",
                        "dateOfBirth", "1990-05-10",
                        "addressLine", "1 Test Street"),
                token, Map.class);
        assertThat(customer.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        String customerId = (String) customer.getBody().get("id");
        assertThat(customerId).isNotBlank();

        // open an account with 1,000.00
        ResponseEntity<Map> account = exchange("/api/accounts", HttpMethod.POST,
                Map.of("customerId", customerId, "accountType", "SAVINGS", "currency", "INR",
                        "openingDeposit", 1000.00, "dailyTransferLimit", 50000.00),
                token, Map.class);
        assertThat(account.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        String accountNumber = (String) account.getBody().get("accountNumber");
        assertThat(account.getBody().get("balance")).isEqualTo(1000.00);

        // deposit 250.00
        ResponseEntity<Map> deposit = exchange("/api/accounts/" + accountNumber + "/deposit",
                HttpMethod.POST, Map.of("amount", 250.00, "description", "cash"), token, Map.class);
        assertThat(deposit.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(deposit.getBody().get("balance")).isEqualTo(1250.00);

        // transfer 200.00 to the seeded internal account
        ResponseEntity<Map> transfer = exchange("/api/transfers", HttpMethod.POST,
                Map.of("sourceAccountNumber", accountNumber,
                        "targetAccountNumber", "1000000001",
                        "targetBankCode", "BANK001",
                        "beneficiaryName", "Aarav Mehta",
                        "amount", 200.00,
                        "currency", "INR",
                        "description", "integration transfer"),
                token, Map.class);
        assertThat(transfer.getStatusCode()).isEqualTo(HttpStatus.CREATED);
        assertThat(transfer.getBody().get("status")).isEqualTo("DEBITED");
        String transferId = (String) transfer.getBody().get("id");

        // source balance and ledger are consistent
        var persisted = accountRepository.findByAccountNumber(accountNumber).orElseThrow();
        assertThat(persisted.getBalance()).isEqualByComparingTo(new BigDecimal("1050.00"));

        // the debit and the outbox event were committed in the same transaction
        assertThat(outboxEventRepository.countByPublishedAtIsNull()).isPositive();

        ResponseEntity<Map> fetched = exchange("/api/transfers/" + transferId, HttpMethod.GET, null, token, Map.class);
        assertThat(fetched.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(fetched.getBody().get("status")).isEqualTo("DEBITED");
    }

    @Test
    void invalidTransferPayloadReturnsFieldErrors() {
        String token = login("teller1", "Teller@123");

        ResponseEntity<ApiError> response = exchange("/api/transfers", HttpMethod.POST,
                Map.of("sourceAccountNumber", "12",
                        "targetAccountNumber", "abc",
                        "targetBankCode", "bank",
                        "beneficiaryName", "",
                        "amount", -5,
                        "currency", "inr"),
                token, ApiError.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.BAD_REQUEST);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().code()).isEqualTo("VALIDATION_FAILED");
        assertThat(response.getBody().fieldErrors()).isNotEmpty();
    }

    private String login(String username, String password) {
        ResponseEntity<LoginResponse> response = rest.postForEntity("/api/auth/login",
                new HttpEntity<>(Map.of("username", username, "password", password), jsonHeaders()),
                LoginResponse.class);
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        return response.getBody().accessToken();
    }

    private HttpHeaders jsonHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        return headers;
    }

    private <T> ResponseEntity<T> exchange(String path, HttpMethod method, Object body,
                                           String token, Class<T> responseType) {
        HttpHeaders headers = jsonHeaders();
        headers.setBearerAuth(token);
        return rest.exchange(path, method, new HttpEntity<>(body, headers), responseType);
    }
}
