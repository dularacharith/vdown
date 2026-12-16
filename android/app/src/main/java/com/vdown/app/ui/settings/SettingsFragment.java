package com.vdown.app.ui.settings;

import android.os.Bundle;
import android.net.Uri;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;
import android.widget.Toast;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.vdown.app.R;
import com.vdown.app.ui.AppTheme;
import com.vdown.app.ui.MainActivity;
import com.vdown.app.utils.DownloadStorage;

public class SettingsFragment extends Fragment {
    private final androidx.activity.result.ActivityResultLauncher<Uri> folderPicker =
            registerForActivityResult(new ActivityResultContracts.OpenDocumentTree(), folder -> {
                if (folder == null) return;
                try {
                    DownloadStorage.selectFolder(requireContext(), folder);
                    if (getView() != null) updateValues(requireView());
                } catch (RuntimeException e) {
                    Toast.makeText(requireContext(), R.string.folder_unavailable, Toast.LENGTH_LONG).show();
                }
            });

    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container,
            @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_settings, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        try {
            String version = requireContext().getPackageManager()
                    .getPackageInfo(requireContext().getPackageName(), 0).versionName;
            ((TextView) view.findViewById(R.id.tv_version)).setText(
                    getString(R.string.settings_version, version));
        } catch (android.content.pm.PackageManager.NameNotFoundException ignored) {
            view.findViewById(R.id.tv_version).setVisibility(View.GONE);
        }
        updateValues(view);

        view.findViewById(R.id.row_theme).setOnClickListener(v -> open(SettingsPicker.Kind.THEME));
        view.findViewById(R.id.row_default_quality).setOnClickListener(v -> open(SettingsPicker.Kind.VIDEO));
        view.findViewById(R.id.row_default_audio).setOnClickListener(v -> open(SettingsPicker.Kind.AUDIO));
        view.findViewById(R.id.row_storage).setOnClickListener(v -> openFolderOptions());

        getChildFragmentManager().setFragmentResultListener(SettingsPicker.TAG, getViewLifecycleOwner(),
                (key, result) -> {
                    int index = result.getInt(SettingsPicker.INDEX);
                    SettingsPicker.Kind kind = SettingsPicker.Kind.valueOf(result.getString(SettingsPicker.KIND));
                    switch (kind) {
                        case THEME -> {
                            AppTheme theme = AppTheme.values()[index];
                            if (theme != AppTheme.current(requireContext())) {
                                if (getActivity() instanceof MainActivity) {
                                    ((MainActivity) requireActivity()).changeTheme(theme);
                                }
                            }
                        }
                        case VIDEO -> DownloadDefaults.VIDEO.save(requireContext(), index);
                        case AUDIO -> DownloadDefaults.AUDIO.save(requireContext(), index);
                    }
                    updateValues(view);
                });
    }

    private void openFolderOptions() {
        Uri current = DownloadStorage.selectedFolder(requireContext());
        if (current == null) {
            folderPicker.launch(null);
            return;
        }
        CharSequence[] choices = {getText(R.string.choose_save_folder), getText(R.string.use_default_folder)};
        new MaterialAlertDialogBuilder(requireContext()).setTitle(R.string.settings_download_dir_title)
                .setItems(choices, (dialog, choice) -> {
                    if (choice == 0) folderPicker.launch(current);
                    else {
                        DownloadStorage.selectFolder(requireContext(), null);
                        updateValues(requireView());
                    }
                })
                .setNegativeButton(R.string.btn_cancel, null).show();
    }

    private void open(SettingsPicker.Kind kind) {
        if (getChildFragmentManager().findFragmentByTag(SettingsPicker.TAG) == null) {
            SettingsPicker.forKind(kind).showNow(getChildFragmentManager(), SettingsPicker.TAG);
        }
    }

    public void dismissPicker() {
        Fragment picker = getChildFragmentManager().findFragmentByTag(SettingsPicker.TAG);
        if (picker instanceof SettingsPicker) ((SettingsPicker) picker).dismiss();
    }

    private void updateValues(View view) {
        ((TextView) view.findViewById(R.id.tv_storage_path)).setText(DownloadStorage.folderLabel(requireContext()));
        ((TextView) view.findViewById(R.id.tv_theme_value)).setText(AppTheme.current(requireContext()).label);
        ((TextView) view.findViewById(R.id.tv_default_quality_value)).setText(
                DownloadDefaults.VIDEO.options(requireContext())[DownloadDefaults.VIDEO.selected(requireContext())]);
        ((TextView) view.findViewById(R.id.tv_default_audio_value)).setText(
                DownloadDefaults.AUDIO.options(requireContext())[DownloadDefaults.AUDIO.selected(requireContext())]);
    }
}
