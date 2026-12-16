package com.vdown.app.ui.library;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.databinding.FragmentLibraryBinding;
import com.vdown.app.ui.RedesignUi;
import com.vdown.app.ui.adapters.LibraryAdapter;
import com.vdown.app.ui.player.MediaPreviewDialog;
import java.util.Collections;
import java.util.List;

public class LibraryFragment extends Fragment {
    private static final String FILTER = "library_filter";
    private static final String REVEAL = "reveal_media";
    private FragmentLibraryBinding binding;
    private LibraryAdapter adapter;
    private MediaLibraryModel model;
    private List<MediaEntry> entries = Collections.emptyList();
    private boolean loaded;
    private int filter = R.id.filter_all;
    private String revealLocation;

    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, Bundle state) {
        binding = FragmentLibraryBinding.inflate(inflater, container, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle state) {
        if (state != null) {
            filter = state.getInt(FILTER, R.id.filter_all);
            revealLocation = state.getString(REVEAL);
        }
        model = new androidx.lifecycle.ViewModelProvider(requireActivity()).get(MediaLibraryModel.class);
        adapter = new LibraryAdapter(this::preview, model::refresh);
        binding.recyclerLibrary.setLayoutManager(new LinearLayoutManager(requireContext()));
        binding.recyclerLibrary.setAdapter(adapter);
        binding.libraryFilters.check(filter);
        binding.libraryFilters.setOnCheckedStateChangeListener((group, checked) -> {
            if (checked.isEmpty() || filter == checked.get(0)) return;
            filter = checked.get(0);
            if (filter != R.id.filter_all) revealLocation = null;
            render();
            if (revealLocation == null) binding.recyclerLibrary.scrollToPosition(0);
        });
        binding.swipeRefresh.setColorSchemeColors(RedesignUi.color(view, R.attr.vdownAction));
        binding.swipeRefresh.setProgressBackgroundColorSchemeColor(RedesignUi.color(view, R.attr.vdownSurface));
        binding.swipeRefresh.setOnChildScrollUpCallback((layout, child) -> binding.recyclerLibrary.canScrollVertically(-1));
        binding.swipeRefresh.setOnRefreshListener(model::refresh);
        binding.layoutEmptyLibrary.setText(R.string.tab_loading_library);
        model.snapshots().observe(getViewLifecycleOwner(), value -> {
            entries = value.available();
            loaded = true;
            render();
        });
    }

    @Override public void onResume() {
        super.onResume();
        model.refresh();
    }

    @Override public void onPause() {
        adapter.dismissMenu();
        super.onPause();
    }

    @Override public void onSaveInstanceState(@NonNull Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt(FILTER, filter);
        out.putString(REVEAL, revealLocation);
    }

    public void reveal(String location) {
        revealLocation = location;
        if (binding == null) return;
        binding.libraryFilters.check(R.id.filter_all);
        render();
    }

    private void preview(MediaEntry entry) {
        if (getChildFragmentManager().findFragmentByTag(MediaPreviewDialog.TAG) == null) {
            MediaPreviewDialog.forEntry(entry).showNow(getChildFragmentManager(), MediaPreviewDialog.TAG);
        }
    }

    private void render() {
        if (!loaded || binding == null) return;
        List<MediaEntry> display = new java.util.ArrayList<>(entries);
        if (filter == R.id.filter_audio) display.removeIf(entry -> !entry.isAudio());
        if (filter == R.id.filter_video) display.removeIf(MediaEntry::isAudio);
        adapter.submitList(display, this::scrollToRevealed);
        binding.swipeRefresh.setRefreshing(false);
        binding.layoutEmptyLibrary.setText(filter == R.id.filter_all ? R.string.empty_library : R.string.library_no_match);
        binding.layoutEmptyLibrary.setVisibility(display.isEmpty() ? View.VISIBLE : View.GONE);
        binding.recyclerLibrary.setVisibility(display.isEmpty() ? View.INVISIBLE : View.VISIBLE);
    }

    private void scrollToRevealed() {
        if (revealLocation == null || binding == null) return;
        List<MediaEntry> current = adapter.getCurrentList();
        for (int i = 0; i < current.size(); i++) {
            if (current.get(i).location().equals(revealLocation)) {
                binding.recyclerLibrary.scrollToPosition(i);
                revealLocation = null;
                break;
            }
        }
    }

    @Override public void onDestroyView() {
        adapter.dismissMenu();
        binding.recyclerLibrary.setAdapter(null);
        binding = null;
        adapter = null;
        loaded = false;
        super.onDestroyView();
    }
}
