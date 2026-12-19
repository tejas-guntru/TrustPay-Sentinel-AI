package com.trustpay.sentinel.network;

import android.app.Activity;
import android.os.Handler;
import android.os.Looper;
import java.util.concurrent.*;
import java.util.function.Consumer;

public final class ConnectionManager {
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService workers = Executors.newFixedThreadPool(2);
    private final RequestGate gate = new RequestGate();
    private final Activity activity;
    private Runnable pendingCancel;
    private Runnable deadline;

    public ConnectionManager(Activity activity) { this.activity = activity; }

    public <T> void run(ApiClient client, Callable<T> work, Consumer<T> success,
                        Consumer<ApiException> failure, Runnable restore) {
        long ticket = gate.start();
        if (ticket == 0) return;
        Future<?> task = workers.submit(() -> {
            try {
                T value = work.call();
                ui.post(() -> finish(ticket, () -> success.accept(value), restore));
            } catch (Exception ex) {
                ApiException error = ex instanceof ApiException ? (ApiException)ex : ApiException.invalid();
                ui.post(() -> finish(ticket, () -> failure.accept(error), restore));
            }
        });
        pendingCancel = () -> {
            if (client != null) client.cancel();
            task.cancel(true);
            restore.run();
        };
        deadline = () -> {
            cancel();
            failure.accept(new ApiException("CLIENT_TIMEOUT","Request timed out. Retry when ready.",true,true,null));
        };
        ui.postDelayed(deadline, 20000);
    }

    private void finish(long ticket, Runnable result, Runnable restore) {
        if (!gate.finish(ticket)) return;
        ui.removeCallbacks(deadline);
        pendingCancel = null;
        restore.run();
        if (!activity.isFinishing() && !activity.isDestroyed()) result.run();
    }

    public void cancel() {
        gate.cancel();
        if (deadline != null) ui.removeCallbacks(deadline);
        if (pendingCancel != null) pendingCancel.run();
        pendingCancel = null;
    }

    public void close() {
        cancel();
        workers.shutdownNow();
    }
}
