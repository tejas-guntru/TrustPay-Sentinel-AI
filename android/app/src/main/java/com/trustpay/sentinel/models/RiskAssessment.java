package com.trustpay.sentinel.models;

import java.util.HashSet;

public final class RiskAssessment implements Wire.Checked {
    public String assessment_reference, status, risk_level, evidence_sufficiency, explanation;
    public String recommended_action, fusion_engine_version, created_at;
    public int assessment_version;
    public Integer final_risk_score;
    public Double confidence;
    public ModelOutput[] model_outputs;
    public String[] missing_models, reason_codes;

    public void verify() {
        HashSet<String> ids=new HashSet<>();
        int completed=0;
        for(ModelOutput m:model_outputs) {
            m.verify();
            Wire.require(ids.add(m.model_id));
            if("completed".equals(m.execution_status)) completed++;
        }
        for(String id:missing_models) Wire.require(!ids.contains(id));
        if("analysis_unavailable".equals(status)) {
            Wire.require(completed==0 && final_risk_score==null && confidence==null
                && "unknown".equals(risk_level) && "insufficient_information".equals(recommended_action)
                && evidence_sufficiency.matches("unknown|insufficient"));
        } else {
            boolean incomplete=completed!=model_outputs.length || missing_models.length>0;
            Wire.require(completed>0 && incomplete=="partial".equals(status) && final_risk_score!=null
                    && confidence!=null && !"unknown".equals(risk_level)
                    && evidence_sufficiency.matches("limited|sufficient"));
        }
    }
}
