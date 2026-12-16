package com.vdown.app.ui.library;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.PopupWindow;
import android.widget.TextView;
import androidx.appcompat.content.res.AppCompatResources;
import androidx.core.view.ViewCompat;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.ui.RedesignUi;

public final class LibraryActionsPopup {
    private final PopupWindow popup;
    private final LinearLayout content;
    private final Context context;

    public LibraryActionsPopup(View anchor, MediaEntry entry, Runnable preview, Runnable open,
            Runnable share, Runnable delete) {
        context = anchor.getContext();
        int padding = RedesignUi.dp(context, 6);
        content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(padding, padding, padding, padding);
        ViewCompat.setAccessibilityPaneTitle(content, context.getString(R.string.media_actions));
        var background = RedesignUi.shape(anchor, RedesignUi.color(anchor, R.attr.vdownSurface), 18);
        background.setStroke(RedesignUi.dp(context, 1), RedesignUi.color(anchor, R.attr.vdownOutline));
        popup = new PopupWindow(content, Math.min(RedesignUi.dp(context, 252),
                anchor.getResources().getDisplayMetrics().widthPixels - RedesignUi.dp(context, 28)),
                ViewGroup.LayoutParams.WRAP_CONTENT, true);
        popup.setBackgroundDrawable(background);
        popup.setElevation(RedesignUi.dp(context, 12));
        popup.setOutsideTouchable(true);

        TextView title = new TextView(context);
        title.setText(entry.title());
        title.setTextColor(RedesignUi.color(anchor, R.attr.vdownMuted));
        title.setTextSize(13);
        title.setTypeface(title.getTypeface(), Typeface.BOLD);
        title.setMaxLines(2);
        title.setEllipsize(android.text.TextUtils.TruncateAt.END);
        int inset = RedesignUi.dp(context, 12);
        title.setPadding(inset, inset, inset, padding);
        content.addView(title);

        item(R.string.preview_title, R.drawable.ic_play, preview, false);
        item(R.string.open_full_player, R.drawable.ic_open_player, open, false);
        item(R.string.btn_share, R.drawable.ic_share, share, false);
        View divider = new View(context);
        divider.setBackgroundColor(RedesignUi.color(anchor, R.attr.vdownOutline));
        LinearLayout.LayoutParams line = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                RedesignUi.dp(context, 1));
        line.setMargins(inset, padding, inset, padding);
        content.addView(divider, line);
        item(R.string.btn_delete, R.drawable.ic_delete, delete, true);

        popup.showAsDropDown(anchor, 0, -RedesignUi.dp(context, 4), Gravity.END);
    }

    public void dismiss() {
        popup.dismiss();
    }

    private void item(int title, int icon, Runnable action, boolean delete) {
        TextView row = new TextView(context);
        int ink = RedesignUi.color(content, delete ? R.attr.vdownAction : R.attr.vdownInk);
        row.setText(title);
        row.setTextColor(ink);
        row.setTextSize(16);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setMinHeight(RedesignUi.dp(context, 48));
        row.setFocusable(true);
        int inset = RedesignUi.dp(context, 12);
        row.setPadding(inset, RedesignUi.dp(context, 6), inset, RedesignUi.dp(context, 6));
        Drawable glyph = AppCompatResources.getDrawable(context, icon).mutate();
        glyph.setTint(RedesignUi.color(content, R.attr.vdownAction));
        int size = RedesignUi.dp(context, 20);
        glyph.setBounds(0, 0, size, size);
        row.setCompoundDrawablesRelative(glyph, null, null, null);
        row.setCompoundDrawablePadding(inset);
        row.setBackground(RedesignUi.ripple(row, Color.TRANSPARENT, ink, 10));
        row.setOnClickListener(view -> {
            popup.dismiss();
            action.run();
        });
        content.addView(row, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
    }
}
