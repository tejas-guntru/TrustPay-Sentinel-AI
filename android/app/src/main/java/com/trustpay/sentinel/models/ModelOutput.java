package com.trustpay.sentinel.models;

public final class ModelOutput implements Wire.Checked {
    public String model_id, model_name, model_version, execution_status, risk_level, evidence_sufficiency, error_code;
    public Integer risk_score;
    public Double confidence;
    public String[] reason_codes, evidence_references, warnings;
    public int execution_time_ms;

    public void verify() {
        if ("completed".equals(execution_status)) {
            Wire.require(risk_score!=null && confidence!=null && !"unknown".equals(risk_level)
                    && evidence_sufficiency.matches("sufficient|limited"));
        } else {
            Wire.require(risk_score==null && confidence==null && "unknown".equals(risk_level));
            if ("insufficient_evidence".equals(execution_status))
                Wire.require("insufficient".equals(evidence_sufficiency));
        }
        Wire.require("failed".equals(execution_status)==(error_code!=null));
    }
}
