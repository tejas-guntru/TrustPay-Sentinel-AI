package com.trustpay.sentinel.models;

public final class InputPayload {
    public String upi_id, currency, note, intent;
    public long amount_minor_units;
}
