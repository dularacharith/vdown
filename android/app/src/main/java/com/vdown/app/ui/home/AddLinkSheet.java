package com.vdown.app.ui.home;

import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.annotation.Nullable;
import androidx.appcompat.widget.AppCompatEditText;
import com.google.android.material.button.MaterialButton;
import com.vdown.app.R;
import androidx.lifecycle.ViewModelProvider;
import com.vdown.app.ui.RedesignUi;
import com.vdown.app.ui.VDownSheet;
import java.util.concurrent.Future;

public class AddLinkSheet extends VDownSheet {
    public static final String TAG = "add_link_sheet";
    public static final String URL = "url";
    private AppCompatEditText input;
    private Future<?> inspection;

    @Override protected int title() {
        return R.string.add_link;
    }

    @Override
    protected void populate(LinearLayout content, @Nullable Bundle state) {
        input = new AppCompatEditText(content.getContext());
        input.setId(R.id.add_link_input);
        input.setTextColor(RedesignUi.color(input, R.attr.vdownInk));
        input.setHintTextColor(RedesignUi.color(input, R.attr.vdownMuted));
        input.setHint(R.string.hint_url);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setSingleLine();
        input.setImeOptions(EditorInfo.IME_ACTION_GO);
        input.setBackgroundResource(R.drawable.bg_redesign_surface);
        int inset = RedesignUi.dp(content.getContext(), 12);
        input.setPadding(inset, inset, inset, inset);
        input.setMinHeight(RedesignUi.dp(content.getContext(), 52));
        content.addView(input, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);

        TextView status = new TextView(content.getContext());
        status.setTextColor(RedesignUi.color(status, R.attr.vdownMuted));
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        status.setVisibility(View.GONE);
        content.addView(status);

        LinearLayout actions = new LinearLayout(content.getContext());
        actions.setPadding(0, inset, 0, 0);
        content.addView(actions);
        MaterialButton paste = button(actions, false, R.string.btn_paste);
        MaterialButton check = button(actions, true, R.string.btn_fetch);
        LinearLayout.LayoutParams pasteParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pasteParams.setMarginEnd(inset);
        actions.addView(paste, pasteParams);
        actions.addView(check, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));

        paste.setOnClickListener(view -> {
            String text = LinkInspection.clipboardText(requireContext());
            if (text.isEmpty()) {
                showStatus(status, R.string.clipboard_empty);
                return;
            }
            String url = LinkInspection.findUrl(text);
            input.setText(url == null ? text : url);
            input.setSelection(input.length());
            input.setError(null);
            status.setVisibility(View.GONE);
        });
        check.setOnClickListener(view -> {
            if (inspection != null) return;
            String url = input.getText() == null ? "" : input.getText().toString().trim();
            if (!LinkInspection.isValid(url)) {
                input.setError(getString(R.string.error_empty_url));
                return;
            }
            input.setError(null);
            input.setEnabled(false);
            paste.setEnabled(false);
            check.setEnabled(false);
            showStatus(status, R.string.fetching_info);
            inspection = LinkInspection.run(url, media -> {
                if (inspection == null || !isAdded()) return;
                inspection = null;
                if (media == null) {
                    input.setEnabled(true);
                    paste.setEnabled(true);
                    check.setEnabled(true);
                    showStatus(status, R.string.error_failed_fetch);
                    return;
                }
                Bundle result = new Bundle();
                result.putString(URL, url);
                new ViewModelProvider(requireActivity()).get(HomeMediaState.class).shortcutResult = media;
                dismissAllowingStateLoss();
                getParentFragmentManager().setFragmentResult(TAG, result);
            });
        });
        input.setOnEditorActionListener((view, action, event) ->
                action == EditorInfo.IME_ACTION_GO && check.performClick());
    }

    private static void showStatus(TextView status, int message) {
        status.setText(message);
        status.setVisibility(View.VISIBLE);
    }

    @Override
    public void onDismiss(@androidx.annotation.NonNull android.content.DialogInterface dialog) {
        cancelInspection();
        super.onDismiss(dialog);
    }

    @Override
    public void onDestroyView() {
        cancelInspection();
        input = null;
        super.onDestroyView();
    }

    private void cancelInspection() {
        if (inspection != null) inspection.cancel(true);
        inspection = null;
    }
}
