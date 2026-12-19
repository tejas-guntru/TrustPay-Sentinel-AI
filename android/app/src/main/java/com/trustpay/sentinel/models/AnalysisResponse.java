package com.trustpay.sentinel.models;

import com.google.gson.Gson;
import java.util.Arrays;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

public final class AnalysisResponse implements Wire.Checked {
    public String schema_version, request_id, client_request_id, status, analysis_source, message;
    public RiskAssessment assessment;
    public ModelOutput[] model_outputs;
    public InterventionRecommendation[] interventions;
    public String[] warnings;
    public int processing_time_ms;

    public void verify() {
        if(status.equals("completed") || status.equals("partial")) {
            Wire.require(assessment!=null && status.equals(assessment.status));
            assessment.verify();
            Gson gson=new Gson();
            Wire.require(gson.toJsonTree(model_outputs).equals(gson.toJsonTree(assessment.model_outputs)));
        } else {
            Wire.require(assessment==null && model_outputs.length==0 && interventions.length==0);
            if(status.equals("analysis_unavailable"))
                Wire.require(Arrays.asList(warnings).contains("MODEL_UNAVAILABLE"));
        }
    }

    /** Existing UI accepts only completed results. Never substitute an absent score. */
    public JSONObject completedResult() throws JSONException {
        Wire.require("completed".equals(status) && "backend".equals(analysis_source));
        return new JSONObject().put("request_id",request_id).put("risk_score",assessment.final_risk_score)
            .put("risk_level",assessment.risk_level).put("confidence",assessment.confidence)
            .put("reasons",new JSONArray().put(assessment.explanation))
            .put("recommended_action",assessment.recommended_action.replace('_',' '));
    }
}
