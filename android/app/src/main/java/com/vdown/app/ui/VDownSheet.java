package com.vdown.app.ui;

import android.content.Context;
import android.os.Bundle;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import android.content.res.ColorStateList;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.widget.NestedScrollView;
import com.google.android.material.bottomsheet.BottomSheetBehavior;
import com.google.android.material.bottomsheet.BottomSheetDialog;
import com.google.android.material.bottomsheet.BottomSheetDialogFragment;
import com.google.android.material.button.MaterialButton;
import com.vdown.app.R;

public abstract class VDownSheet extends BottomSheetDialogFragment {
    protected abstract int title();
    protected abstract void populate(LinearLayout content, @Nullable Bundle state);

    @Override
    public int getTheme() {
        return R.style.ThemeOverlay_VDown_Sheet;
    }

    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, ViewGroup container, Bundle state) {
        Context context = inflater.getContext();
        NestedScrollView scroll = new NestedScrollView(context);
        LinearLayout content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setFocusableInTouchMode(true);
        int padding = RedesignUi.dp(context, 16);
        content.setPadding(padding, RedesignUi.dp(context, 12), padding, padding);
        scroll.addView(content);

        View handle = new View(context);
        handle.setBackground(RedesignUi.shape(handle, RedesignUi.color(handle, R.attr.vdownMuted), 4));
        LinearLayout.LayoutParams grip = new LinearLayout.LayoutParams(
                RedesignUi.dp(context, 46), RedesignUi.dp(context, 5));
        grip.gravity = Gravity.CENTER_HORIZONTAL;
        grip.bottomMargin = padding;
        content.addView(handle, grip);

        TextView heading = new TextView(context);
        heading.setTextAppearance(com.google.android.material.R.style.TextAppearance_Material3_HeadlineSmall);
        heading.setTypeface(heading.getTypeface(), android.graphics.Typeface.BOLD);
        heading.setTextColor(RedesignUi.color(heading, R.attr.vdownInk));
        heading.setText(title());
        ViewCompat.setAccessibilityHeading(heading, true);
        ViewCompat.setAccessibilityPaneTitle(scroll, getString(title()));
        heading.setPadding(0, 0, 0, padding);
        content.addView(heading);

        populate(content, state);
        MaterialButton cancel = button(content, false, R.string.btn_cancel);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        params.topMargin = padding;
        content.addView(cancel, params);
        cancel.setOnClickListener(view -> dismiss());
        content.requestFocus();
        return scroll;
    }

    protected MaterialButton button(View parent, boolean primary, int text) {
        MaterialButton button = new MaterialButton(parent.getContext());
        button.setText(text);
        button.setAllCaps(false);
        button.setTextSize(16);
        button.setTypeface(button.getTypeface(), android.graphics.Typeface.BOLD);
        int background = RedesignUi.color(parent, primary ? R.attr.vdownAction : R.attr.vdownTint);
        int ink = RedesignUi.color(parent, primary ? R.attr.vdownOnAction : R.attr.vdownInk);
        int muted = RedesignUi.color(parent, R.attr.vdownMuted);
        int surface = RedesignUi.color(parent, R.attr.vdownSurface);
        int[][] states = {{-android.R.attr.state_enabled}, {}};
        button.setBackgroundTintList(new ColorStateList(states, new int[]{surface, background}));
        button.setTextColor(new ColorStateList(states, new int[]{muted, ink}));
        button.setInsetTop(0);
        button.setInsetBottom(0);
        button.setCornerRadius(RedesignUi.dp(parent.getContext(), 14));
        button.setMinHeight(RedesignUi.dp(parent.getContext(), 48));
        return button;
    }

    @Override
    public void onStart() {
        super.onStart();
        BottomSheetDialog dialog = (BottomSheetDialog) requireDialog();
        dialog.getBehavior().setSkipCollapsed(true);
        dialog.getBehavior().setState(BottomSheetBehavior.STATE_EXPANDED);
        if (dialog.getWindow() != null) {
            WindowCompat.getInsetsController(dialog.getWindow(), dialog.getWindow().getDecorView())
                    .setAppearanceLightNavigationBars(AppTheme.current(requireContext()) != AppTheme.AMOLED);
        }
    }
}
