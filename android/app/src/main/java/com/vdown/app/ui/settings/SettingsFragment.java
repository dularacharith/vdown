package com.vdown.app.ui.settings;

import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import com.vdown.app.R;
import com.vdown.app.utils.FileUtils;

public class SettingsFragment extends Fragment {

    private static final String PREFS_NAME = "vdown_prefs";
    private static final String KEY_QUALITY_IDX = "default_video_quality_idx";
    private static final String KEY_AUDIO_IDX = "default_audio_format_idx";

    private static final String[] VIDEO_OPTIONS = {
            "Best Available (4K)",
            "1080p Full HD",
            "720p HD",
            "480p SD"
    };

    private static final String[] AUDIO_OPTIONS = {
            "MP3 (320 kbps)",
            "MP3 (256 kbps)",
            "MP3 (192 kbps)",
            "FLAC (Lossless)",
            "M4A / AAC"
    };

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_settings, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        TextView tvStoragePath = view.findViewById(R.id.tv_storage_path);
        try {
            tvStoragePath.setText(FileUtils.getVDownDirectory().getAbsolutePath());
        } catch (Exception ignored) {}

        SharedPreferences prefs = requireContext().getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        TextView tvQualityVal = view.findViewById(R.id.tv_default_quality_value);
        TextView tvAudioVal = view.findViewById(R.id.tv_default_audio_value);

        int qIdx = Math.max(0, Math.min(VIDEO_OPTIONS.length - 1, prefs.getInt(KEY_QUALITY_IDX, 0)));
        int aIdx = Math.max(0, Math.min(AUDIO_OPTIONS.length - 1, prefs.getInt(KEY_AUDIO_IDX, 0)));
        tvQualityVal.setText(VIDEO_OPTIONS[qIdx]);
        tvAudioVal.setText(AUDIO_OPTIONS[aIdx]);

        View rowQuality = view.findViewById(R.id.row_default_quality);
        rowQuality.setOnClickListener(v -> {
            int current = Math.max(0, Math.min(VIDEO_OPTIONS.length - 1, prefs.getInt(KEY_QUALITY_IDX, 0)));
            new AlertDialog.Builder(requireContext())
                    .setTitle(R.string.settings_default_quality_title)
                    .setSingleChoiceItems(VIDEO_OPTIONS, current, (dialog, which) -> {
                        prefs.edit().putInt(KEY_QUALITY_IDX, which).apply();
                        tvQualityVal.setText(VIDEO_OPTIONS[which]);
                        dialog.dismiss();
                    })
                    .setNegativeButton(android.R.string.cancel, null)
                    .show();
        });

        View rowAudio = view.findViewById(R.id.row_default_audio);
        rowAudio.setOnClickListener(v -> {
            int current = Math.max(0, Math.min(AUDIO_OPTIONS.length - 1, prefs.getInt(KEY_AUDIO_IDX, 0)));
            new AlertDialog.Builder(requireContext())
                    .setTitle(R.string.settings_default_audio_title)
                    .setSingleChoiceItems(AUDIO_OPTIONS, current, (dialog, which) -> {
                        prefs.edit().putInt(KEY_AUDIO_IDX, which).apply();
                        tvAudioVal.setText(AUDIO_OPTIONS[which]);
                        dialog.dismiss();
                    })
                    .setNegativeButton(android.R.string.cancel, null)
                    .show();
        });
    }
}
