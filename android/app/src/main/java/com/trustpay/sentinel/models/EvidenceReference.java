package com.trustpay.sentinel.models;

public final class EvidenceReference implements Wire.Checked {
    public String evidence_id, evidence_type, source_type, source_reference;
    public String sanitized_description, field_reference, verification_status;
    public Double confidence;

    public void verify() {
        if ("externally_verified".equals(verification_status))
            Wire.require("authorized_external".equals(source_type));
    }
}
