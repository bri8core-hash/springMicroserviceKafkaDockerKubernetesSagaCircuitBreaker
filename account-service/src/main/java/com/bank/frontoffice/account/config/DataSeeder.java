package com.bank.frontoffice.account.config;

import com.bank.frontoffice.account.domain.AccountTransaction;
import com.bank.frontoffice.account.domain.AppUser;
import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.Customer;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.AppUserRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.CustomerRepository;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.enums.TransactionType;
import com.bank.frontoffice.common.enums.UserRole;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * Seeds the demo users, customers and accounts exactly once. Disable with
 * {@code bank.seed.enabled=false} (e.g. in production or integration tests).
 */
@Component
@ConditionalOnProperty(name = "bank.seed.enabled", havingValue = "true", matchIfMissing = true)
public class DataSeeder implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(DataSeeder.class);

    private final AppUserRepository userRepository;
    private final CustomerRepository customerRepository;
    private final BankAccountRepository accountRepository;
    private final AccountTransactionRepository transactionRepository;
    private final PasswordEncoder passwordEncoder;
    private final boolean seedDemoData;

    public DataSeeder(AppUserRepository userRepository,
                      CustomerRepository customerRepository,
                      BankAccountRepository accountRepository,
                      AccountTransactionRepository transactionRepository,
                      PasswordEncoder passwordEncoder,
                      @Value("${bank.seed.demo-data:true}") boolean seedDemoData) {
        this.userRepository = userRepository;
        this.customerRepository = customerRepository;
        this.accountRepository = accountRepository;
        this.transactionRepository = transactionRepository;
        this.passwordEncoder = passwordEncoder;
        this.seedDemoData = seedDemoData;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        seedUser("teller1", "Teller@123", "Priya Sharma", UserRole.TELLER);
        seedUser("manager1", "Manager@123", "Rahul Verma", UserRole.MANAGER);
        seedUser("admin", "Admin@123", "System Administrator", UserRole.ADMIN);

        if (seedDemoData) {
            Customer aarav = ensureCustomer("CUS1000001", "Aarav", "Mehta",
                    "aarav.mehta@example.com", "+91 98765 43210", "AADHAAR-1234",
                    LocalDate.of(1988, 4, 12), "12 MG Road, Bengaluru 560001");
            Customer diya = ensureCustomer("CUS1000002", "Diya", "Nair",
                    "diya.nair@example.com", "+91 99887 76655", "AADHAAR-5678",
                    LocalDate.of(1993, 9, 3), "44 Marine Drive, Kochi 682031");
            Customer rohan = ensureCustomer("CUS1000003", "Rohan", "Iyer",
                    "rohan.iyer@example.com", "+91 90000 11223", "AADHAAR-9012",
                    LocalDate.of(1980, 1, 22), "7 Anna Salai, Chennai 600002");

            ensureAccount("1000000001", aarav, AccountType.CURRENT, new BigDecimal("250000.00"));
            ensureAccount("1000000002", diya, AccountType.SAVINGS, new BigDecimal("125000.50"));
            ensureAccount("1000000003", rohan, AccountType.SAVINGS, new BigDecimal("80000.00"));

            log.info("Seeded demo customers CUS1000001..3 and accounts 1000000001..3");
        }
    }

    private void seedUser(String username, String password, String fullName, UserRole role) {
        if (!userRepository.existsByUsername(username)) {
            userRepository.save(new AppUser(username, passwordEncoder.encode(password), fullName, role, null));
            log.info("Seeded {} user '{}'", role, username);
        }
    }

    /**
     * Row-by-row idempotency: a previous run may have committed customers but failed on
     * accounts, and vice versa. Seeding must converge instead of relying on a table count.
     */
    private Customer ensureCustomer(String customerNumber, String firstName, String lastName,
                                    String email, String phone, String nationalId,
                                    LocalDate dateOfBirth, String address) {
        return customerRepository.findByCustomerNumber(customerNumber)
                .orElseGet(() -> customerRepository.save(new Customer(customerNumber, firstName, lastName,
                        email, phone, nationalId, dateOfBirth, address)));
    }

    private void ensureAccount(String accountNumber, Customer customer, AccountType type,
                               BigDecimal openingBalance) {
        if (accountRepository.existsByAccountNumber(accountNumber)) {
            return;
        }
        BankAccount account = accountRepository.save(new BankAccount(
                accountNumber, customer.getId(), type, "INR", openingBalance, new BigDecimal("500000.00")));
        transactionRepository.save(new AccountTransaction(
                account.getId(), account.getAccountNumber(), TransactionType.DEPOSIT, openingBalance,
                account.getBalance(), "OPEN-" + accountNumber, "Opening deposit", null));
    }
}
