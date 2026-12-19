package com.trustpay.sentinel.network;

/** Called only on the UI thread. Late completions cannot claim a new request. */
public final class RequestGate {
    private long serial;
    private long active;

    public long start() {
        if (active != 0) return 0;
        return active = ++serial;
    }

    public boolean finish(long ticket) {
        if (ticket == 0 || ticket != active) return false;
        active = 0;
        return true;
    }

    public void cancel() { active = 0; }
}
