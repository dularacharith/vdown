package com.vdown.app.ui.library;

import android.app.Application;
import androidx.annotation.NonNull;
import androidx.lifecycle.AndroidViewModel;
import androidx.lifecycle.LiveData;
import androidx.lifecycle.MutableLiveData;
import com.vdown.app.utils.MediaLibrary;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class MediaLibraryModel extends AndroidViewModel {
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final MutableLiveData<MediaLibrary.Snapshot> snapshots = new MutableLiveData<>();
    private Future<?> refresh;

    public MediaLibraryModel(@NonNull Application application) {
        super(application);
    }

    public LiveData<MediaLibrary.Snapshot> snapshots() {
        return snapshots;
    }

    public void refresh() {
        if (refresh != null) refresh.cancel(true);
        refresh = worker.submit(() -> {
            MediaLibrary.Snapshot snapshot = MediaLibrary.read(getApplication());
            if (!Thread.currentThread().isInterrupted()) snapshots.postValue(snapshot);
        });
    }

    @Override protected void onCleared() {
        worker.shutdownNow();
    }
}
