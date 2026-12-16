package com.vdown.app.ui.downloads;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.lifecycle.ViewModelProvider;
import androidx.recyclerview.widget.LinearLayoutManager;
import com.vdown.app.R;
import com.vdown.app.data.DownloadItem;
import com.vdown.app.databinding.FragmentDownloadsBinding;
import com.vdown.app.service.DownloadManager;
import com.vdown.app.ui.MainActivity;
import com.vdown.app.ui.adapters.DownloadAdapter;
import com.vdown.app.ui.adapters.HistoryAdapter;
import com.vdown.app.ui.library.MediaLibraryModel;
import java.util.List;

public class DownloadsFragment extends Fragment implements DownloadManager.DownloadListener {
    private static final String HISTORY = "history_selected";
    private static final String ERROR = "download_error";
    private FragmentDownloadsBinding binding;
    private DownloadAdapter activeAdapter;
    private HistoryAdapter historyAdapter;
    private DownloadManager manager;
    private MediaLibraryModel model;
    private boolean showHistory;
    private boolean historyEmpty = true;
    private String lastError;

    @Nullable @Override public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container,
            @Nullable Bundle state) {
        binding = FragmentDownloadsBinding.inflate(inflater, container, false);
        return binding.getRoot();
    }

    @Override public void onViewCreated(@NonNull View view, @Nullable Bundle state) {
        if (state != null) {
            showHistory = state.getBoolean(HISTORY);
            lastError = state.getString(ERROR);
        }
        activeAdapter = new DownloadAdapter();
        historyAdapter = new HistoryAdapter(entry -> {
            if (getActivity() instanceof MainActivity) ((MainActivity) requireActivity()).navigateToLibrary(entry.location());
        });
        binding.recyclerDownloads.setLayoutManager(new LinearLayoutManager(requireContext()));
        binding.recyclerDownloads.setAdapter(activeAdapter);
        binding.recyclerDownloadHistory.setLayoutManager(new LinearLayoutManager(requireContext()));
        binding.recyclerDownloadHistory.setAdapter(historyAdapter);
        binding.downloadsSections.check(showHistory ? R.id.downloads_history : R.id.downloads_active);
        binding.downloadsSections.setOnCheckedStateChangeListener((group, checked) -> {
            if (checked.isEmpty()) return;
            showHistory = checked.get(0) == R.id.downloads_history;
            if (showHistory) model.refresh();
            render();
        });

        model = new ViewModelProvider(requireActivity()).get(MediaLibraryModel.class);
        model.snapshots().observe(getViewLifecycleOwner(), snapshot -> {
            historyEmpty = snapshot.history().isEmpty();
            historyAdapter.submitList(snapshot.history());
            render();
        });
        manager = DownloadManager.getInstance(requireContext());
        manager.addListener(this);
        refreshActive();
    }

    @Override public void onResume() {
        super.onResume();
        if (showHistory) model.refresh();
        refreshActive();
    }

    @Override public void onSaveInstanceState(@NonNull Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean(HISTORY, showHistory);
        out.putString(ERROR, lastError);
    }

    public void showActive() {
        showHistory = false;
        lastError = null;
        if (binding != null) {
            binding.downloadsSections.check(R.id.downloads_active);
            render();
        }
    }

    private void refreshActive() {
        if (binding == null) return;
        List<DownloadItem> active = manager.getActiveDownloads();
        activeAdapter.updateList(active);
        render();
    }

    private void render() {
        if (binding == null) return;
        binding.recyclerDownloads.setVisibility(showHistory ? View.GONE : View.VISIBLE);
        binding.recyclerDownloadHistory.setVisibility(showHistory ? View.VISIBLE : View.GONE);
        boolean empty = showHistory ? historyEmpty : activeAdapter.getItemCount() == 0;
        binding.layoutEmptyDownloads.setVisibility(empty ? View.VISIBLE : View.GONE);
        binding.layoutEmptyDownloads.setText(showHistory ? R.string.empty_download_history : R.string.empty_downloads);
        binding.downloadError.setVisibility(!showHistory && lastError != null ? View.VISIBLE : View.GONE);
        if (lastError != null) binding.downloadError.setText(lastError);
    }

    @Override public void onDownloadProgress(DownloadItem item) { refreshActive(); }
    @Override public void onDownloadListChanged() { refreshActive(); }

    @Override public void onDownloadCompleted(DownloadItem item) {
        model.refresh();
        refreshActive();
    }

    @Override public void onDownloadFailed(DownloadItem item, String error) {
        lastError = getString(R.string.download_error_detail,
                error == null || error.isEmpty() ? getString(R.string.download_error_unknown) : error);
        refreshActive();
    }

    @Override public void onDestroyView() {
        manager.removeListener(this);
        binding = null;
        super.onDestroyView();
    }
}
