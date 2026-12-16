package com.vdown.app.ui.adapters;

import android.view.LayoutInflater;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.recyclerview.widget.DiffUtil;
import androidx.recyclerview.widget.ListAdapter;
import androidx.recyclerview.widget.RecyclerView;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.databinding.ItemDownloadHistoryBinding;
import com.vdown.app.utils.FormatUtils;
import java.text.DateFormat;
import java.util.Date;
import java.util.function.Consumer;

public final class HistoryAdapter extends ListAdapter<MediaEntry, HistoryAdapter.Row> {
    private static final DiffUtil.ItemCallback<MediaEntry> DIFF = new DiffUtil.ItemCallback<>() {
        @Override public boolean areItemsTheSame(@NonNull MediaEntry first, @NonNull MediaEntry second) {
            return first.location().equals(second.location());
        }

        @Override public boolean areContentsTheSame(@NonNull MediaEntry first, @NonNull MediaEntry second) {
            return first.equals(second);
        }
    };

    private final Consumer<MediaEntry> openLibrary;
    private final DateFormat date = DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT);

    public HistoryAdapter(Consumer<MediaEntry> openLibrary) {
        super(DIFF);
        this.openLibrary = openLibrary;
        setStateRestorationPolicy(StateRestorationPolicy.PREVENT_WHEN_EMPTY);
    }

    @NonNull @Override public Row onCreateViewHolder(@NonNull ViewGroup parent, int type) {
        return new Row(ItemDownloadHistoryBinding.inflate(LayoutInflater.from(parent.getContext()), parent, false));
    }

    @Override public void onBindViewHolder(@NonNull Row row, int position) {
        MediaEntry entry = getItem(position);
        row.binding.historyTitle.setText(entry.title());
        row.binding.historyDetails.setText(date.format(new Date(entry.savedAt())) + " · " + FormatUtils.formatBytes(entry.size()));
        row.binding.historyIcon.setImageResource(entry.isAudio() ? R.drawable.ic_audio : R.drawable.ic_video);
        row.binding.getRoot().setContentDescription(row.itemView.getContext().getString(
                R.string.show_in_library, entry.title()) + ", " + row.binding.historyDetails.getText());
        row.binding.getRoot().setOnClickListener(view -> openLibrary.accept(entry));
    }

    static final class Row extends RecyclerView.ViewHolder {
        final ItemDownloadHistoryBinding binding;
        Row(ItemDownloadHistoryBinding binding) {
            super(binding.getRoot());
            this.binding = binding;
        }
    }
}
