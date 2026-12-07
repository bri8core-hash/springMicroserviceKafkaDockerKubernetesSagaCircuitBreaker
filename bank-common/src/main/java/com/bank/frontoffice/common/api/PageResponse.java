package com.bank.frontoffice.common.api;

import java.util.List;

/**
 * Transport friendly page envelope (keeps Spring Data types out of the API contract).
 */
public record PageResponse<T>(
        List<T> content,
        int page,
        int size,
        long totalElements,
        int totalPages) {

    public static <T> PageResponse<T> of(List<T> content, int page, int size, long totalElements) {
        int totalPages = size <= 0 ? 0 : (int) Math.ceil((double) totalElements / size);
        return new PageResponse<>(List.copyOf(content), page, size, totalElements, totalPages);
    }
}
