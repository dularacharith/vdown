package com.vdown.app.ui.adapters;

import android.graphics.drawable.Drawable;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import androidx.annotation.NonNull;
import androidx.appcompat.content.res.AppCompatResources;
import androidx.recyclerview.widget.RecyclerView;
import com.bumptech.glide.Glide;
import com.bumptech.glide.RequestManager;
import com.vdown.app.R;
import com.vdown.app.data.DownloadItem;
import com.vdown.app.databinding.ItemDownloadBinding;
import com.vdown.app.service.DownloadManager;
import com.vdown.app.ui.RedesignUi;
import com.vdown.app.utils.FormatUtils;
import java.util.ArrayList;
import java.util.List;

public class DownloadAdapter extends RecyclerView.Adapter<DownloadAdapter.ViewHolder> {
    private final List<DownloadItem> items = new ArrayList<>();

    public DownloadAdapter() {
        setStateRestorationPolicy(StateRestorationPolicy.PREVENT_WHEN_EMPTY);
    }

    public void updateList(List<DownloadItem> newItems) {
        items.clear();
        items.addAll(newItems);
        notifyDataSetChanged();
    }

    @NonNull @Override
    public ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        return new ViewHolder(ItemDownloadBinding.inflate(LayoutInflater.from(parent.getContext()), parent, false),
                Glide.with(parent));
    }

    @Override
    public void onBindViewHolder(@NonNull ViewHolder holder, int position) {
        DownloadItem item = items.get(position);
        ItemDownloadBinding binding = holder.binding;
        binding.tvDownloadTitle.setText(item.getTitle());
        boolean queued = item.getStatus() == DownloadItem.Status.PENDING;
        if (queued) binding.tvDownloadStatus.setText(R.string.status_queued);
        else binding.tvDownloadStatus.setText(item.getProgressPercent() + "% · "
                + FormatUtils.formatSpeed(item.getSpeedBytesPerSec()) + " · "
                + FormatUtils.formatEta(item.getEtaSeconds()));

        binding.progressDownload.setVisibility(queued ? View.GONE : View.VISIBLE);
        binding.progressDownload.setProgress(item.getProgressPercent());
        binding.tvDownloadSize.setVisibility(queued ? View.GONE : View.VISIBLE);
        String total = item.getTotalBytes() > 0 ? FormatUtils.formatBytes(item.getTotalBytes()) : "—";
        binding.tvDownloadSize.setText(FormatUtils.formatBytes(item.getDownloadedBytes()) + " / " + total);

        if (!item.getId().equals(holder.boundId)) {
            holder.boundId = item.getId();
            ImageView thumbnail = binding.ivDownloadIcon;
            Drawable placeholder = AppCompatResources.getDrawable(thumbnail.getContext(),
                    item.isAudioOnly() ? R.drawable.ic_audio : R.drawable.ic_video).mutate();
            placeholder.setTint(RedesignUi.color(thumbnail, R.attr.vdownMuted));
            holder.images.clear(thumbnail);
            thumbnail.setScaleType(ImageView.ScaleType.CENTER);
            thumbnail.setImageDrawable(placeholder);
            if (item.getThumbnailUrl() != null && !item.getThumbnailUrl().isEmpty()) {
                holder.images.load(item.getThumbnailUrl())
                        .centerCrop().placeholder(placeholder).error(placeholder).into(thumbnail);
            }
            binding.btnCancelDownload.setOnClickListener(view ->
                    DownloadManager.getInstance(view.getContext()).cancelDownload(item.getId()));
        }
    }

    @Override
    public void onViewRecycled(@NonNull ViewHolder holder) {
        holder.boundId = null;
        holder.images.clear(holder.binding.ivDownloadIcon);
        super.onViewRecycled(holder);
    }

    @Override public int getItemCount() {
        return items.size();
    }

    static class ViewHolder extends RecyclerView.ViewHolder {
        final ItemDownloadBinding binding;
        final RequestManager images;
        String boundId;

        ViewHolder(ItemDownloadBinding binding, RequestManager images) {
            super(binding.getRoot());
            this.binding = binding;
            this.images = images;
            View cancel = binding.btnCancelDownload;
            cancel.setBackground(RedesignUi.ripple(cancel, RedesignUi.color(cancel, R.attr.vdownTint),
                    RedesignUi.color(cancel, R.attr.vdownInk), 12));
        }
    }
}
