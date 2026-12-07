package com.bank.frontoffice.account.web;

import com.bank.frontoffice.account.service.AccountService;
import com.bank.frontoffice.account.web.dto.AccountResponse;
import com.bank.frontoffice.account.web.dto.MoneyMovementRequest;
import com.bank.frontoffice.account.web.dto.OpenAccountRequest;
import com.bank.frontoffice.account.web.dto.TransactionResponse;
import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.AccountStatus;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.net.URI;
import java.util.UUID;

@RestController
@RequestMapping("/api/accounts")
public class AccountController {

    private final AccountService accountService;

    public AccountController(AccountService accountService) {
        this.accountService = accountService;
    }

    @GetMapping
    public PageResponse<AccountResponse> list(
            @RequestParam(required = false) UUID customerId,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return accountService.list(customerId, page, size);
    }

    @GetMapping("/{accountNumber}")
    public AccountResponse get(@PathVariable String accountNumber) {
        return accountService.get(accountNumber);
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('TELLER','MANAGER','ADMIN')")
    public ResponseEntity<AccountResponse> open(@Valid @RequestBody OpenAccountRequest request) {
        AccountResponse created = accountService.openAccount(request);
        return ResponseEntity.created(URI.create("/api/accounts/" + created.accountNumber())).body(created);
    }

    @PostMapping("/{accountNumber}/deposit")
    @PreAuthorize("hasAnyRole('TELLER','MANAGER','ADMIN')")
    public AccountResponse deposit(@PathVariable String accountNumber,
                                   @Valid @RequestBody MoneyMovementRequest request) {
        return accountService.deposit(accountNumber, request);
    }

    @PostMapping("/{accountNumber}/withdraw")
    @PreAuthorize("hasAnyRole('TELLER','MANAGER','ADMIN')")
    public AccountResponse withdraw(@PathVariable String accountNumber,
                                    @Valid @RequestBody MoneyMovementRequest request) {
        return accountService.withdraw(accountNumber, request);
    }

    @GetMapping("/{accountNumber}/transactions")
    public PageResponse<TransactionResponse> transactions(
            @PathVariable String accountNumber,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return accountService.transactions(accountNumber, page, size);
    }

    @PatchMapping("/{accountNumber}/status")
    @PreAuthorize("hasAnyRole('MANAGER','ADMIN')")
    public AccountResponse changeStatus(@PathVariable String accountNumber,
                                        @RequestParam AccountStatus status) {
        return accountService.changeStatus(accountNumber, status);
    }
}
