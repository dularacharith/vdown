package com.vdown.app.ui;

import android.content.Context;
import android.content.SharedPreferences;
import com.vdown.app.R;

public enum AppTheme {
    TERRACOTTA(R.style.Theme_VDown, R.string.theme_terracotta, 0xFF99462F),
    PURPLE(R.style.Theme_VDown_Purple, R.string.theme_purple, 0xFFD8C7FF),
    AMOLED(R.style.Theme_VDown_Amoled, R.string.theme_amoled, 0xFF202020);

    private static final String KEY = "app_theme";
    public final int style;
    public final int label;
    public final int swatch;

    AppTheme(int style, int label, int swatch) {
        this.style = style;
        this.label = label;
        this.swatch = swatch;
    }

    public static SharedPreferences preferences(Context context) {
        return context.getSharedPreferences("vdown_prefs", Context.MODE_PRIVATE);
    }

    public static AppTheme current(Context context) {
        String saved = preferences(context).getString(KEY, TERRACOTTA.name());
        for (AppTheme theme : values()) {
            if (theme.name().equals(saved)) return theme;
        }
        return TERRACOTTA;
    }

    public void save(Context context) {
        preferences(context).edit().putString(KEY, name()).apply();
    }
}
