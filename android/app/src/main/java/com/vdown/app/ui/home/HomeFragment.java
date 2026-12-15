package com.vdown.app.ui.home;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import com.bumptech.glide.Glide;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.button.MaterialButtonToggleGroup;
import com.google.android.material.card.MaterialCardView;
import com.google.android.material.chip.Chip;
import com.google.android.material.chip.ChipGroup;
import com.vdown.app.R;
import com.vdown.app.data.DownloadItem;
import com.vdown.app.data.MediaFormat;
import com.vdown.app.data.MediaInfo;
import com.vdown.app.engine.ExtractionEngine;
import com.vdown.app.service.DownloadManager;
import com.vdown.app.ui.MainActivity;
import com.vdown.app.utils.FormatUtils;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class HomeFragment extends Fragment {

    private static final String PREFS_NAME = "vdown_prefs";

    private EditText etUrl;
    private ImageButton btnPasteUrl, btnClearUrl, btnInspect;
    private MaterialButton btnDownloadMedia, btnClipboardUse;
    private MaterialCardView cardClipboardBanner, cardMediaInfo;
    private TextView tvClipboardText, tvMediaTitle, tvMediaAuthor, tvDuration, tvPlatformBadge;
    private ImageView ivThumbnail;
    private LinearLayout layoutLoading;
    private MaterialButtonToggleGroup toggleType;
    private View scrollVideoQualities, scrollAudioQualities;
    private ChipGroup chipGroupVideo, chipGroupAudio;

    private final ExtractionEngine extractionEngine = new ExtractionEngine();
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private MediaInfo currentMediaInfo;
    private String detectedClipboardUrl;
    private String pendingUrl = null;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_home, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        etUrl = view.findViewById(R.id.et_url);
        btnPasteUrl = view.findViewById(R.id.btn_paste_url);
        btnClearUrl = view.findViewById(R.id.btn_clear_url);
        btnInspect = view.findViewById(R.id.btn_inspect);
        btnDownloadMedia = view.findViewById(R.id.btn_download_media);
        btnClipboardUse = view.findViewById(R.id.btn_clipboard_use);

        cardClipboardBanner = view.findViewById(R.id.card_clipboard_banner);
        tvClipboardText = view.findViewById(R.id.tv_clipboard_text);

        cardMediaInfo = view.findViewById(R.id.card_media_info);
        tvMediaTitle = view.findViewById(R.id.tv_media_title);
        tvMediaAuthor = view.findViewById(R.id.tv_media_author);
        tvDuration = view.findViewById(R.id.tv_duration);
        tvPlatformBadge = view.findViewById(R.id.tv_platform_badge);
        ivThumbnail = view.findViewById(R.id.iv_thumbnail);

        layoutLoading = view.findViewById(R.id.layout_loading);
        toggleType = view.findViewById(R.id.toggle_type);
        scrollVideoQualities = view.findViewById(R.id.scroll_video_qualities);
        scrollAudioQualities = view.findViewById(R.id.scroll_audio_qualities);
        chipGroupVideo = view.findViewById(R.id.chip_group_video);
        chipGroupAudio = view.findViewById(R.id.chip_group_audio);

        applyDefaultPresetChips();
        setupListeners(view);
        if (pendingUrl != null) {
            String urlToInspect = pendingUrl;
            pendingUrl = null;
            etUrl.setText(urlToInspect);
            inspectUrl(urlToInspect);
        } else {
            checkClipboard();
        }
    }

    private void applyDefaultPresetChips() {
        try {
            SharedPreferences prefs = requireContext().getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
            int qIndex = prefs.getInt("default_video_quality_idx", 0);
            int[] vIds = {R.id.chip_v_best, R.id.chip_v_1080, R.id.chip_v_720, R.id.chip_v_480};
            if (qIndex >= 0 && qIndex < vIds.length) {
                chipGroupVideo.check(vIds[qIndex]);
            }
            int aIndex = prefs.getInt("default_audio_format_idx", 0);
            int[] aIds = {R.id.chip_a_mp3_320, R.id.chip_a_mp3_256, R.id.chip_a_mp3_192, R.id.chip_a_flac, R.id.chip_a_m4a};
            if (aIndex >= 0 && aIndex < aIds.length) {
                chipGroupAudio.check(aIds[aIndex]);
            }
        } catch (Exception ignored) {}
    }

    private void setupListeners(View root) {
        btnPasteUrl.setOnClickListener(v -> pasteFromClipboard());

        btnClearUrl.setOnClickListener(v -> {
            etUrl.setText("");
            cardMediaInfo.setVisibility(View.GONE);
            currentMediaInfo = null;
        });

        etUrl.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
                boolean hasText = s != null && s.length() > 0;
                btnClearUrl.setVisibility(hasText ? View.VISIBLE : View.GONE);
            }

            @Override
            public void afterTextChanged(Editable s) {}
        });

        etUrl.setOnEditorActionListener((v, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_GO || actionId == EditorInfo.IME_ACTION_DONE) {
                triggerInspectFromInput();
                return true;
            }
            return false;
        });

        btnInspect.setOnClickListener(v -> triggerInspectFromInput());

        btnClipboardUse.setOnClickListener(v -> {
            if (detectedClipboardUrl != null) {
                etUrl.setText(detectedClipboardUrl);
                cardClipboardBanner.setVisibility(View.GONE);
                inspectUrl(detectedClipboardUrl);
            }
        });

        toggleType.addOnButtonCheckedListener((group, checkedId, isChecked) -> {
            if (!isChecked) return;
            if (checkedId == R.id.btn_toggle_video) {
                scrollVideoQualities.setVisibility(View.VISIBLE);
                scrollAudioQualities.setVisibility(View.GONE);
            } else if (checkedId == R.id.btn_toggle_audio) {
                scrollVideoQualities.setVisibility(View.GONE);
                scrollAudioQualities.setVisibility(View.VISIBLE);
            }
        });

        btnDownloadMedia.setOnClickListener(v -> startDownload());

        View.OnClickListener platformClickListener = v -> {
            if (v instanceof Chip) {
                String platform = ((Chip) v).getText().toString();
                Toast.makeText(requireContext(), "Paste your " + platform + " link above", Toast.LENGTH_SHORT).show();
                etUrl.requestFocus();
            }
        };

        View py = root.findViewById(R.id.chip_p_youtube);
        View pt = root.findViewById(R.id.chip_p_tiktok);
        View pi = root.findViewById(R.id.chip_p_instagram);
        View pf = root.findViewById(R.id.chip_p_facebook);
        View px = root.findViewById(R.id.chip_p_twitter);
        View pd = root.findViewById(R.id.chip_p_direct);
        if (py != null) py.setOnClickListener(platformClickListener);
        if (pt != null) pt.setOnClickListener(platformClickListener);
        if (pi != null) pi.setOnClickListener(platformClickListener);
        if (pf != null) pf.setOnClickListener(platformClickListener);
        if (px != null) px.setOnClickListener(platformClickListener);
        if (pd != null) pd.setOnClickListener(platformClickListener);
    }

    private void triggerInspectFromInput() {
        String url = etUrl.getText() != null ? etUrl.getText().toString().trim() : "";
        if (url.isEmpty()) {
            Toast.makeText(requireContext(), R.string.error_empty_url, Toast.LENGTH_SHORT).show();
            return;
        }
        inspectUrl(url);
    }

    public void setUrlAndInspect(String url) {
        if (url == null || url.trim().isEmpty()) return;
        String clean = url.trim();
        this.pendingUrl = clean;
        if (etUrl != null) {
            pendingUrl = null;
            etUrl.setText(clean);
            inspectUrl(clean);
        }
    }

    private void pasteFromClipboard() {
        ClipboardManager cm = (ClipboardManager) requireContext().getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null && cm.hasPrimaryClip()) {
            ClipData clip = cm.getPrimaryClip();
            if (clip != null && clip.getItemCount() > 0) {
                CharSequence text = clip.getItemAt(0).getText();
                if (text != null) {
                    etUrl.setText(text.toString().trim());
                    Toast.makeText(requireContext(), "Link pasted", Toast.LENGTH_SHORT).show();
                }
            }
        }
    }

    private void checkClipboard() {
        try {
            ClipboardManager cm = (ClipboardManager) requireContext().getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null && cm.hasPrimaryClip()) {
                ClipData clip = cm.getPrimaryClip();
                if (clip != null && clip.getItemCount() > 0) {
                    CharSequence text = clip.getItemAt(0).getText();
                    if (text != null) {
                        String s = text.toString().trim();
                        if (s.startsWith("http://") || s.startsWith("https://")) {
                            detectedClipboardUrl = s;
                            tvClipboardText.setText("Detected: " + s);
                            cardClipboardBanner.setVisibility(View.VISIBLE);
                        }
                    }
                }
            }
        } catch (Exception ignored) {}
    }

    private void inspectUrl(String url) {
        layoutLoading.setVisibility(View.VISIBLE);
        cardMediaInfo.setVisibility(View.GONE);
        btnInspect.setEnabled(false);

        executor.submit(() -> {
            try {
                MediaInfo info = extractionEngine.extract(url);
                mainHandler.post(() -> onExtractionSuccess(info));
            } catch (Exception e) {
                mainHandler.post(() -> onExtractionError(e.getMessage()));
            }
        });
    }

    private void onExtractionSuccess(MediaInfo info) {
        layoutLoading.setVisibility(View.GONE);
        btnInspect.setEnabled(true);
        currentMediaInfo = info;

        cardMediaInfo.setVisibility(View.VISIBLE);
        tvMediaTitle.setText(info.getTitle());
        tvMediaAuthor.setText(info.getAuthor());
        tvPlatformBadge.setText(info.getPlatform());

        if (info.getDurationSeconds() > 0) {
            tvDuration.setVisibility(View.VISIBLE);
            tvDuration.setText(FormatUtils.formatDuration(info.getDurationSeconds()));
        } else {
            tvDuration.setVisibility(View.GONE);
        }

        if (info.getThumbnailUrl() != null && !info.getThumbnailUrl().isEmpty()) {
            Glide.with(this)
                    .load(info.getThumbnailUrl())
                    .placeholder(R.drawable.ic_video)
                    .centerCrop()
                    .into(ivThumbnail);
        } else {
            ivThumbnail.setImageResource(R.drawable.ic_video);
        }
    }

    private void onExtractionError(String error) {
        layoutLoading.setVisibility(View.GONE);
        btnInspect.setEnabled(true);
        Toast.makeText(requireContext(), "Extraction error: " + (error != null ? error : "Unknown"), Toast.LENGTH_LONG).show();
    }

    private int getSelectedTargetHeight() {
        int checkedId = chipGroupVideo.getCheckedChipId();
        if (checkedId == R.id.chip_v_1080) return 1080;
        if (checkedId == R.id.chip_v_720) return 720;
        if (checkedId == R.id.chip_v_480) return 480;
        return 2160;
    }

    private String getSelectedVideoQualityLabel() {
        int checkedId = chipGroupVideo.getCheckedChipId();
        if (checkedId == R.id.chip_v_1080) return "1080p HD";
        if (checkedId == R.id.chip_v_720) return "720p HD";
        if (checkedId == R.id.chip_v_480) return "480p SD";
        return "Best Available";
    }

    private String[] getSelectedAudioSpec() {
        int checkedId = chipGroupAudio.getCheckedChipId();
        if (checkedId == R.id.chip_a_mp3_256) return new String[]{"mp3", "MP3 256k"};
        if (checkedId == R.id.chip_a_mp3_192) return new String[]{"mp3", "MP3 192k"};
        if (checkedId == R.id.chip_a_flac) return new String[]{"flac", "FLAC Lossless"};
        if (checkedId == R.id.chip_a_m4a) return new String[]{"m4a", "M4A / AAC"};
        return new String[]{"mp3", "MP3 320k"};
    }

    private MediaFormat pickBestVideoFormat(List<MediaFormat> formats, int targetHeight) {
        if (formats == null || formats.isEmpty()) return null;
        if (targetHeight >= 2160) return formats.get(0);
        MediaFormat bestMatch = null;
        int bestHeight = -1;
        for (MediaFormat f : formats) {
            int h = f.getQualityHeight();
            if (h > 0 && h <= targetHeight && h > bestHeight) {
                bestHeight = h;
                bestMatch = f;
            }
        }
        return bestMatch != null ? bestMatch : formats.get(0);
    }

    private void startDownload() {
        if (currentMediaInfo == null) {
            Toast.makeText(requireContext(), "No media selected", Toast.LENGTH_SHORT).show();
            return;
        }

        boolean isAudio = toggleType.getCheckedButtonId() == R.id.btn_toggle_audio;
        String downloadUrl = null;
        String extension = isAudio ? "mp3" : "mp4";
        String qualityLabel = isAudio ? "MP3 320k" : getSelectedVideoQualityLabel();

        if (isAudio) {
            String[] spec = getSelectedAudioSpec();
            extension = spec[0];
            qualityLabel = spec[1];
            if (!currentMediaInfo.getAudioFormats().isEmpty()) {
                MediaFormat f = currentMediaInfo.getAudioFormats().get(0);
                downloadUrl = f.getDownloadUrl();
                if (f.getExtension() != null && !f.getExtension().isEmpty() && extension.equals("m4a")) {
                    extension = f.getExtension();
                }
            } else if (!currentMediaInfo.getVideoFormats().isEmpty()) {
                MediaFormat f = currentMediaInfo.getVideoFormats().get(0);
                downloadUrl = f.getDownloadUrl();
            }
        } else {
            MediaFormat f = pickBestVideoFormat(currentMediaInfo.getVideoFormats(), getSelectedTargetHeight());
            if (f != null) {
                downloadUrl = f.getDownloadUrl();
                if (f.getExtension() != null && !f.getExtension().isEmpty()) {
                    extension = f.getExtension();
                }
                if (f.getLabel() != null && !f.getLabel().isEmpty()) {
                    qualityLabel = f.getLabel();
                }
            }
        }

        if (downloadUrl == null) {
            Toast.makeText(requireContext(), "No stream URL found", Toast.LENGTH_SHORT).show();
            return;
        }

        DownloadItem item = new DownloadItem(
                "dl_" + System.currentTimeMillis(),
                currentMediaInfo.getTitle(),
                currentMediaInfo.getUrl(),
                downloadUrl,
                extension,
                isAudio
        );
        item.setThumbnailUrl(currentMediaInfo.getThumbnailUrl());
        item.setQualityLabel(qualityLabel);

        DownloadManager.getInstance(requireContext()).startDownload(item);

        Toast.makeText(requireContext(), "Download started: " + item.getTitle(), Toast.LENGTH_SHORT).show();

        if (getActivity() instanceof MainActivity) {
            ((MainActivity) getActivity()).navigateToDownloads();
        }
    }
}
