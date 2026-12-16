package com.vdown.app.service;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import androidx.core.content.ContextCompat;
import com.vdown.app.data.DownloadItem;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.utils.DownloadStorage;
import com.vdown.app.utils.MediaLibrary;
import java.io.IOException;
import java.io.InputStream;
import java.io.InterruptedIOException;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import okhttp3.Call;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.ResponseBody;

public class DownloadManager {
    private static volatile DownloadManager instance;
    private final Context context;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newFixedThreadPool(3);
    private final OkHttpClient httpClient = new OkHttpClient.Builder()
            .connectTimeout(30, TimeUnit.SECONDS).readTimeout(60, TimeUnit.SECONDS)
            .followRedirects(true).build();
    private final List<DownloadItem> activeDownloads = new CopyOnWriteArrayList<>();
    private final ConcurrentHashMap<String, Work> downloadTasks = new ConcurrentHashMap<>();
    private final CopyOnWriteArrayList<DownloadListener> listeners = new CopyOnWriteArrayList<>();

    public interface DownloadListener {
        void onDownloadProgress(DownloadItem item);
        void onDownloadCompleted(DownloadItem item);
        void onDownloadFailed(DownloadItem item, String error);
        void onDownloadListChanged();
    }

    private DownloadManager(Context context) {
        this.context = context.getApplicationContext();
    }

    public static DownloadManager getInstance(Context context) {
        if (instance == null) {
            synchronized (DownloadManager.class) {
                if (instance == null) instance = new DownloadManager(context);
            }
        }
        return instance;
    }

    public void addListener(DownloadListener listener) {
        listeners.addIfAbsent(listener);
    }

    public void removeListener(DownloadListener listener) {
        listeners.remove(listener);
    }

    public List<DownloadItem> getActiveDownloads() {
        return new ArrayList<>(activeDownloads);
    }

    public void startDownload(DownloadItem item) {
        Request request;
        try {
            request = new Request.Builder().url(item.getDownloadUrl())
                    .header("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36").build();
        } catch (IllegalArgumentException e) {
            fail(item, e);
            return;
        }
        Work work = new Work(item, httpClient.newCall(request), DownloadStorage.selectedFolder(context));
        if (downloadTasks.putIfAbsent(item.getId(), work) != null) return;
        activeDownloads.add(0, item);
        notifyListChanged();

        try {
            ContextCompat.startForegroundService(context, new Intent(context, DownloadService.class));
            executor.execute(work.task);
        } catch (RuntimeException e) {
            downloadTasks.remove(item.getId(), work);
            fail(item, e);
        }
    }

    public void cancelDownload(String itemId) {
        Work work = downloadTasks.get(itemId);
        if (work == null || !work.terminal.compareAndSet(false, true)) return;
        work.call.cancel();
        work.task.cancel(true);
        work.item.setStatus(DownloadItem.Status.CANCELED);
        downloadTasks.remove(itemId, work);
        activeDownloads.remove(work.item);
        notifyListChanged();
    }

    private void runDownload(Work work) {
        DownloadItem item = work.item;
        if (work.call.isCanceled()) return;
        item.setStatus(DownloadItem.Status.DOWNLOADING);
        notifyProgress(item);

        boolean publishing = false;
        try (Response response = work.call.execute()) {
            if (!response.isSuccessful()) throw new IOException("Server returned HTTP " + response.code());
            ResponseBody body = response.body();
            if (body == null) throw new IOException("Empty response body from server");
            item.setTotalBytes(Math.max(0, body.contentLength()));

            try (DownloadStorage.Destination destination = DownloadStorage.create(context, work.folder,
                    item.getTitle(), item.getExtension(), item.isAudioOnly())) {
                long bytes;
                try (InputStream input = body.byteStream(); OutputStream output = destination.open()) {
                    bytes = copy(work, input, output);
                }
                if (bytes == 0 || (item.getTotalBytes() > 0 && bytes != item.getTotalBytes())) {
                    throw new IOException("The transfer ended before the file was complete");
                }
                if (!work.terminal.compareAndSet(false, true)) return;
                publishing = true;
                MediaEntry entry = destination.finish(bytes);
                MediaLibrary.record(context, entry);
                item.setDestinationPath(entry.location());
                item.setStatus(DownloadItem.Status.COMPLETED);
                item.setProgressPercent(100);
                item.setDownloadedBytes(bytes);
                activeDownloads.remove(item);
                notifyCompleted(item);
                notifyListChanged();
            }
        } catch (Exception e) {
            if (publishing || work.terminal.compareAndSet(false, true)) fail(item, e);
        } finally {
            downloadTasks.remove(item.getId(), work);
        }
    }

    private long copy(Work work, InputStream input, OutputStream output) throws IOException {
        DownloadItem item = work.item;
        long total = item.getTotalBytes();
        byte[] buffer = new byte[32 * 1024];
        long bytes = 0;
        long previousBytes = 0;
        long previousTime = android.os.SystemClock.elapsedRealtime();
        int read;
        while ((read = input.read(buffer)) != -1) {
            if (work.call.isCanceled()) throw new InterruptedIOException("Canceled");
            output.write(buffer, 0, read);
            bytes += read;
            long now = android.os.SystemClock.elapsedRealtime();
            if (now - previousTime >= 500) {
                double speed = (bytes - previousBytes) * 1000.0 / (now - previousTime);
                item.setDownloadedBytes(bytes);
                item.setSpeedBytesPerSec(speed);
                if (total > 0) {
                    item.setProgressPercent((int) Math.min(100, bytes * 100.0 / total));
                    if (speed > 0) item.setEtaSeconds((long) (Math.max(0, total - bytes) / speed));
                }
                notifyProgress(item);
                previousTime = now;
                previousBytes = bytes;
            }
        }
        return bytes;
    }

    private void fail(DownloadItem item, Exception error) {
        item.setStatus(DownloadItem.Status.FAILED);
        item.setErrorMessage(error.getLocalizedMessage());
        activeDownloads.remove(item);
        notifyFailed(item, item.getErrorMessage());
        notifyListChanged();
    }

    private final class Work {
        final DownloadItem item;
        final Call call;
        final Uri folder;
        final AtomicBoolean terminal = new AtomicBoolean();
        final FutureTask<Void> task;

        Work(DownloadItem item, Call call, Uri folder) {
            this.item = item;
            this.call = call;
            this.folder = folder;
            task = new FutureTask<>(() -> runDownload(this), null);
        }
    }

    private void notifyProgress(DownloadItem item) {
        mainHandler.post(() -> {
            for (DownloadListener listener : listeners) {
                listener.onDownloadProgress(item);
            }
        });
    }

    private void notifyCompleted(DownloadItem item) {
        mainHandler.post(() -> {
            for (DownloadListener listener : listeners) {
                listener.onDownloadCompleted(item);
            }
        });
    }

    private void notifyFailed(DownloadItem item, String error) {
        mainHandler.post(() -> {
            for (DownloadListener listener : listeners) {
                listener.onDownloadFailed(item, error);
            }
        });
    }

    private void notifyListChanged() {
        mainHandler.post(() -> {
            for (DownloadListener listener : listeners) {
                listener.onDownloadListChanged();
            }
        });
    }
}
