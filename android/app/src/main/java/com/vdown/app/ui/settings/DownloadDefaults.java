package com.vdown.app.ui.settings;

import android.content.Context;
import com.vdown.app.R;
import com.vdown.app.ui.AppTheme;

public enum DownloadDefaults {
    VIDEO("default_video_quality_idx", R.array.video_defaults),
    AUDIO("default_audio_format_idx", R.array.audio_defaults);

    private final String key;
    private final int options;

    DownloadDefaults(String key, int options) {
        this.key = key;
        this.options = options;
    }

    public String[] options(Context context) {
        return context.getResources().getStringArray(options);
    }

    public int selected(Context context) {
        int index = AppTheme.preferences(context).getInt(key, 0);
        return Math.max(0, Math.min(options(context).length - 1, index));
    }

    void save(Context context, int index) {
        AppTheme.preferences(context).edit().putInt(key, index).apply();
    }
}
