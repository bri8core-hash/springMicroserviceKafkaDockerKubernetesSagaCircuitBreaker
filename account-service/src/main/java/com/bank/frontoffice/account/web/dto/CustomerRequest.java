package com.bank.frontoffice.account.web.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Past;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.LocalDate;

public record CustomerRequest(
        @NotBlank(message = "firstName is required")
        @Size(min = 2, max = 80, message = "firstName must be between 2 and 80 characters")
        @Pattern(regexp = "^[\\p{L} .'-]+$", message = "firstName contains invalid characters")
        String firstName,

        @NotBlank(message = "lastName is required")
        @Size(min = 1, max = 80, message = "lastName must be between 1 and 80 characters")
        @Pattern(regexp = "^[\\p{L} .'-]+$", message = "lastName contains invalid characters")
        String lastName,

        @NotBlank(message = "email is required")
        @Email(message = "email must be a valid address")
        @Size(max = 160)
        String email,

        @NotBlank(message = "phone is required")
        @Pattern(regexp = "^[0-9+ -]{7,20}$", message = "phone must contain 7 to 20 digits, spaces, '+' or '-'")
        String phone,

        @Size(max = 30)
        String nationalId,

        @Past(message = "dateOfBirth must be in the past")
        LocalDate dateOfBirth,

        @Size(max = 255)
        String addressLine) {
}
