package com.trustpay.sentinel.models;

public final class InterventionRecommendation {
    public String intervention_type, recommendation_status, warning_message, recommended_action;
    public String[] verification_questions, evidence_references;
    public boolean requires_user_confirmation;
}
