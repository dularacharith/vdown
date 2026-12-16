package com.vdown.app.ui.settings;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.RadioGroup;
import androidx.annotation.Nullable;
import androidx.appcompat.widget.AppCompatRadioButton;
import androidx.core.graphics.drawable.DrawableCompat;
import androidx.appcompat.content.res.AppCompatResources;
import com.vdown.app.R;
import com.vdown.app.ui.AppTheme;
import com.vdown.app.ui.RedesignUi;
import com.vdown.app.ui.VDownSheet;

public class SettingsPicker extends VDownSheet {
    static final String TAG = "settings_picker";
    static final String KIND = "kind";
    static final String INDEX = "index";

    enum Kind {
        THEME(R.string.settings_theme_title), VIDEO(R.string.settings_default_quality_title),
        AUDIO(R.string.settings_default_audio_title);

        final int title;
        Kind(int title) { this.title = title; }
    }

    static SettingsPicker forKind(Kind kind) {
        SettingsPicker sheet = new SettingsPicker();
        Bundle arguments = new Bundle();
        arguments.putString(KIND, kind.name());
        sheet.setArguments(arguments);
        return sheet;
    }

    private Kind kind() {
        return Kind.valueOf(requireArguments().getString(KIND));
    }

    @Override protected int title() {
        return kind().title;
    }

    @Override
    protected void populate(LinearLayout content, @Nullable Bundle state) {
        Context context = content.getContext();
        Kind kind = kind();
        AppTheme[] themes = AppTheme.values();
        String[] options;
        int selected;
        switch (kind) {
            case THEME -> {
                options = new String[themes.length];
                for (int i = 0; i < themes.length; i++) options[i] = getString(themes[i].label);
                selected = AppTheme.current(context).ordinal();
            }
            case VIDEO -> {
                options = DownloadDefaults.VIDEO.options(context);
                selected = DownloadDefaults.VIDEO.selected(context);
            }
            default -> {
                options = DownloadDefaults.AUDIO.options(context);
                selected = DownloadDefaults.AUDIO.selected(context);
            }
        }

        RadioGroup rows = new RadioGroup(context);
        rows.setOrientation(LinearLayout.VERTICAL);
        content.addView(rows, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        int ink = RedesignUi.color(content, R.attr.vdownInk);
        int muted = RedesignUi.color(content, R.attr.vdownMuted);
        int action = RedesignUi.color(content, R.attr.vdownAction);
        int tint = RedesignUi.color(content, R.attr.vdownTint);
        int surface = RedesignUi.color(content, R.attr.vdownSurface);

        for (int i = 0; i < options.length; i++) {
            AppCompatRadioButton row = new AppCompatRadioButton(context);
            row.setId(android.view.View.generateViewId());
            row.setSaveEnabled(false);
            row.setText(options[i]);
            row.setTextColor(ink);
            row.setTextSize(16);
            row.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setMinHeight(RedesignUi.dp(context, 48));
            row.setPadding(RedesignUi.dp(context, 12), RedesignUi.dp(context, 8),
                    RedesignUi.dp(context, 12), RedesignUi.dp(context, 8));
            row.setBackground(RedesignUi.ripple(row, i == selected ? tint : surface, ink, 14));
            // Use the native radio drawable on the trailing side, with a separate leading swatch or glyph.
            android.graphics.drawable.Drawable radio = DrawableCompat.wrap(row.getButtonDrawable().mutate());
            DrawableCompat.setTintList(radio, new ColorStateList(
                    new int[][]{{android.R.attr.state_checked}, {}}, new int[]{action, muted}));
            row.setButtonDrawable((android.graphics.drawable.Drawable) null);
            int size = RedesignUi.dp(context, 24);
            radio.setBounds(0, 0, size, size);

            android.graphics.drawable.Drawable leading;
            if (kind == Kind.THEME) {
                leading = RedesignUi.shape(row, themes[i].swatch, 6);
            } else {
                leading = AppCompatResources.getDrawable(context,
                        kind == Kind.VIDEO ? R.drawable.ic_video : R.drawable.ic_audio).mutate();
                DrawableCompat.setTint(leading, action);
            }
            leading.setBounds(0, 0, size, size);
            row.setCompoundDrawablesRelative(leading, null, radio, null);
            row.setCompoundDrawablePadding(RedesignUi.dp(context, 12));
            rows.addView(row, new RadioGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            if (i == selected) rows.check(row.getId());

            int index = i;
            row.setOnClickListener(view -> {
                Bundle result = new Bundle();
                result.putString(KIND, kind.name());
                result.putInt(INDEX, index);
                dismiss();
                getParentFragmentManager().setFragmentResult(TAG, result);
            });
        }
    }
}
