package com.vdown.app.ui.adapters;

import android.content.Context;
import android.graphics.drawable.Drawable;
import android.media.MediaMetadataRetriever;
import android.os.Handler;
import android.os.Looper;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.appcompat.content.res.AppCompatResources;
import androidx.recyclerview.widget.DiffUtil;
import androidx.recyclerview.widget.ListAdapter;
import androidx.recyclerview.widget.RecyclerView;
import com.bumptech.glide.Glide;
import com.bumptech.glide.RequestManager;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.databinding.ItemLibraryBinding;
import com.vdown.app.ui.RedesignUi;
import com.vdown.app.ui.library.LibraryActionsPopup;
import com.vdown.app.utils.FileUtils;
import com.vdown.app.utils.FormatUtils;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.Consumer;

public class LibraryAdapter extends ListAdapter<MediaEntry, LibraryAdapter.ViewHolder> {
    private static final ExecutorService METADATA = Executors.newFixedThreadPool(2);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static final android.util.LruCache<String, Long> DURATIONS = new android.util.LruCache<>(128);
    private static final DiffUtil.ItemCallback<MediaEntry> MEDIA_DIFF = new DiffUtil.ItemCallback<>() {
        @Override public boolean areItemsTheSame(@NonNull MediaEntry oldEntry, @NonNull MediaEntry newEntry) {
            return oldEntry.location().equals(newEntry.location());
        }
        @Override public boolean areContentsTheSame(@NonNull MediaEntry oldEntry, @NonNull MediaEntry newEntry) {
            return oldEntry.equals(newEntry);
        }
    };
    private final Consumer<MediaEntry> onPreview;
    private final Runnable onItemDeleted;
    private LibraryActionsPopup actionsPopup;

    public LibraryAdapter(Consumer<MediaEntry> onPreview, Runnable onItemDeleted) {
        super(MEDIA_DIFF);
        this.onPreview = onPreview;
        this.onItemDeleted = onItemDeleted;
        setStateRestorationPolicy(StateRestorationPolicy.PREVENT_WHEN_EMPTY);
    }

    @NonNull @Override
    public ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        return new ViewHolder(ItemLibraryBinding.inflate(LayoutInflater.from(parent.getContext()), parent, false),
                Glide.with(parent));
    }

    @Override
    public void onBindViewHolder(@NonNull ViewHolder holder, int position) {
        MediaEntry entry = getItem(position);
        ItemLibraryBinding binding = holder.binding;
        Context context = binding.getRoot().getContext();
        binding.tvLibraryTitle.setText(entry.title());
        binding.tvLibraryDetails.setText(context.getString(entry.isAudio() ? R.string.type_audio : R.string.type_video)
                + " · " + FormatUtils.formatBytes(entry.size()));

        Drawable placeholder = AppCompatResources.getDrawable(context,
                entry.isAudio() ? R.drawable.ic_audio : R.drawable.ic_video).mutate();
        placeholder.setTint(RedesignUi.color(binding.getRoot(), R.attr.vdownMuted));
        ImageView thumbnail = binding.ivLibraryIcon;
        holder.images.clear(thumbnail);
        thumbnail.setScaleType(ImageView.ScaleType.CENTER);
        thumbnail.setImageDrawable(placeholder);
        if (!entry.isAudio()) {
            holder.images.load(entry.thumbnailSource()).centerCrop()
                    .placeholder(placeholder).error(placeholder).into(thumbnail);
        }
        thumbnail.setContentDescription(context.getString(R.string.play_media, entry.title()));
        thumbnail.setOnClickListener(view -> onPreview.accept(entry));
        binding.btnLibraryMore.setOnClickListener(view -> {
            dismissMenu();
            actionsPopup = new LibraryActionsPopup(view, entry, () -> onPreview.accept(entry),
                    () -> FileUtils.openMedia(context, entry), () -> FileUtils.shareMedia(context, entry),
                    () -> confirmDelete(context, entry));
        });
        holder.bindDuration(entry);
    }

    public void dismissMenu() {
        if (actionsPopup != null) actionsPopup.dismiss();
        actionsPopup = null;
    }

    @Override public void onViewRecycled(@NonNull ViewHolder holder) {
        holder.cancelMetadata();
        holder.images.clear(holder.binding.ivLibraryIcon);
        super.onViewRecycled(holder);
    }

    private void confirmDelete(Context context, MediaEntry entry) {
        new MaterialAlertDialogBuilder(context).setTitle(R.string.confirm_delete).setMessage(entry.name())
                .setPositiveButton(R.string.btn_delete, (dialog, which) -> {
                    Context application = context.getApplicationContext();
                    METADATA.execute(() -> {
                        boolean deleted = FileUtils.delete(application, entry);
                        MAIN.post(() -> {
                            if (deleted) onItemDeleted.run();
                            else Toast.makeText(application, R.string.delete_failed, Toast.LENGTH_SHORT).show();
                        });
                    });
                })
                .setNegativeButton(R.string.btn_cancel, null).show();
    }

    private static long duration(Context context, MediaEntry entry) {
        MediaMetadataRetriever retriever = new MediaMetadataRetriever();
        try {
            if (entry.location().startsWith("content:")) retriever.setDataSource(context, entry.contentUri(context));
            else retriever.setDataSource(entry.location());
            String millis = retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION);
            return millis == null ? 0 : Long.parseLong(millis) / 1000;
        } catch (Exception ignored) {
            return 0;
        } finally {
            try {
                retriever.release();
            } catch (Exception ignored) {}
        }
    }

    static class ViewHolder extends RecyclerView.ViewHolder {
        final ItemLibraryBinding binding;
        final RequestManager images;
        private Future<?> metadata;
        private int bindGeneration;

        ViewHolder(ItemLibraryBinding binding, RequestManager images) {
            super(binding.getRoot());
            this.binding = binding;
            this.images = images;
        }

        void bindDuration(MediaEntry entry) {
            cancelMetadata();
            renderDuration(0);
            String key = entry.location() + ":" + entry.savedAt();
            Long cached = DURATIONS.get(key);
            if (cached != null) {
                renderDuration(cached);
                return;
            }
            int generation = bindGeneration;
            Context context = binding.getRoot().getContext().getApplicationContext();
            metadata = METADATA.submit(() -> {
                long seconds = duration(context, entry);
                DURATIONS.put(key, seconds);
                if (!Thread.currentThread().isInterrupted()) {
                    MAIN.post(() -> {
                        if (generation == bindGeneration) renderDuration(seconds);
                    });
                }
            });
        }

        void cancelMetadata() {
            bindGeneration++;
            if (metadata != null) metadata.cancel(true);
            metadata = null;
        }

        private void renderDuration(long seconds) {
            binding.tvLibraryDuration.setVisibility(seconds > 0 ? View.VISIBLE : View.GONE);
            if (seconds > 0) binding.tvLibraryDuration.setText(FormatUtils.formatDuration(seconds));
        }
    }
}
