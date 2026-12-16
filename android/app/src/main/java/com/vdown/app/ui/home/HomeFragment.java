package com.vdown.app.ui.home;

import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Toast;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.lifecycle.ViewModelProvider;
import androidx.core.content.ContextCompat;
import com.bumptech.glide.Glide;
import com.vdown.app.R;
import com.vdown.app.data.DownloadItem;
import com.vdown.app.data.MediaFormat;
import com.vdown.app.data.MediaInfo;
import com.vdown.app.databinding.FragmentHomeBinding;
import com.vdown.app.service.DownloadManager;
import com.vdown.app.ui.MainActivity;
import com.vdown.app.ui.settings.DownloadDefaults;
import com.vdown.app.utils.FormatUtils;
import com.vdown.app.utils.DownloadStorage;
import java.util.List;
import java.util.concurrent.Future;

public class HomeFragment extends Fragment {
    private static final String REQUEST = "inspection_url";
    private static final String DRAFT = "draft_text";
    private static final String VIDEO_DEFAULT = "applied_video_default";
    private static final String AUDIO_DEFAULT = "applied_audio_default";
    private static final String VIDEO_CHIP = "video_chip";
    private static final String AUDIO_CHIP = "audio_chip";
    private static final String TYPE = "media_type";
    private static final String ERROR = "inspection_error";
    private static final int[] VIDEO_CHIPS = {R.id.chip_v_best, R.id.chip_v_1080, R.id.chip_v_720, R.id.chip_v_480};
    private static final int[] AUDIO_CHIPS = {R.id.chip_a_mp3_320, R.id.chip_a_mp3_256,
            R.id.chip_a_mp3_192, R.id.chip_a_flac, R.id.chip_a_m4a};

    private FragmentHomeBinding binding;
    private HomeMediaState mediaState;
    private TextWatcher draftWatcher;
    private final androidx.activity.result.ActivityResultLauncher<String> legacyStorage =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(), granted -> {
                if (granted && binding != null) startDownload();
                else if (!granted && isAdded()) {
                    Toast.makeText(requireContext(), R.string.download_storage_permission, Toast.LENGTH_LONG).show();
                }
            });
    private String pendingUrl;
    private String detectedClipboardUrl;
    private Future<?> inspection;
    private int generation;
    private int appliedVideoDefault = -1;
    private int appliedAudioDefault = -1;
    private boolean viewRestored;
    private boolean updatingInput;

    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, Bundle state) {
        binding = FragmentHomeBinding.inflate(inflater, container, false);
        return binding.getRoot();
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle state) {
        mediaState = new ViewModelProvider(this).get(HomeMediaState.class);
        binding.btnPasteUrl.setOnClickListener(v -> {
            String text = LinkInspection.clipboardText(requireContext());
            if (text.isEmpty()) {
                Toast.makeText(requireContext(), R.string.clipboard_empty, Toast.LENGTH_SHORT).show();
                return;
            }
            String url = LinkInspection.findUrl(text);
            binding.etUrl.setText(url == null ? text : url);
            binding.etUrl.setSelection(binding.etUrl.length());
            binding.cardClipboardBanner.setVisibility(View.GONE);
        });
        binding.btnClearUrl.setOnClickListener(v -> binding.etUrl.setText(""));
        draftWatcher = new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {
                if (binding == null) return;
                binding.btnClearUrl.setVisibility(s.length() == 0 ? View.GONE : View.VISIBLE);
                if (viewRestored && !updatingInput) {
                    cancelInspection();
                    pendingUrl = null;
                    mediaState.result = null;
                    binding.cardMediaInfo.setVisibility(View.GONE);
                    binding.inspectionError.setVisibility(View.GONE);
                    setLoading(false);
                }
            }
            @Override public void afterTextChanged(Editable s) {}
        };
        binding.etUrl.addTextChangedListener(draftWatcher);
        binding.etUrl.setOnEditorActionListener((v, action, event) -> {
            if (action != EditorInfo.IME_ACTION_GO && action != EditorInfo.IME_ACTION_DONE) return false;
            submitInput();
            return true;
        });
        binding.btnInspect.setOnClickListener(v -> submitInput());
        binding.btnClipboardUse.setOnClickListener(v -> setUrlAndInspect(detectedClipboardUrl));
        binding.toggleType.addOnButtonCheckedListener((group, checked, active) -> {
            if (active) showType(checked);
        });
        binding.btnDownloadMedia.setOnClickListener(v -> startDownload());
    }

    @Override
    public void onViewStateRestored(@Nullable Bundle state) {
        super.onViewStateRestored(state);
        viewRestored = true;
        if (state != null) {
            updatingInput = true;
            String draft = state.getString(DRAFT, "");
            binding.etUrl.setText(draft);
            binding.etUrl.setSelection(draft.length());
            updatingInput = false;
            appliedVideoDefault = state.getInt(VIDEO_DEFAULT, -1);
            appliedAudioDefault = state.getInt(AUDIO_DEFAULT, -1);
            binding.chipGroupVideo.check(state.getInt(VIDEO_CHIP, R.id.chip_v_best));
            binding.chipGroupAudio.check(state.getInt(AUDIO_CHIP, R.id.chip_a_mp3_320));
            binding.toggleType.check(state.getInt(TYPE, R.id.btn_toggle_video));
            showType(binding.toggleType.getCheckedButtonId());
            binding.inspectionError.setVisibility(state.getBoolean(ERROR) ? View.VISIBLE : View.GONE);
            if (pendingUrl == null && mediaState.result == null) pendingUrl = state.getString(REQUEST);
        }
        applyDefaults(false);
        if (pendingUrl != null) {
            if (pendingUrl.contentEquals(binding.etUrl.getText())) requestInspection(pendingUrl);
            else inspect(pendingUrl);
        } else if (mediaState.result != null) {
            displayMedia(mediaState.result);
        } else if (binding.etUrl.length() == 0 && state == null) {
            detectedClipboardUrl = LinkInspection.findUrl(LinkInspection.clipboardText(requireContext()));
            if (detectedClipboardUrl != null) binding.cardClipboardBanner.setVisibility(View.VISIBLE);
        }
    }

    @Override public void onResume() {
        super.onResume();
        applyDefaults(false);
    }

    @Override public void onSaveInstanceState(@NonNull Bundle state) {
        super.onSaveInstanceState(state);
        state.putString(REQUEST, pendingUrl != null ? pendingUrl
                : mediaState == null || mediaState.result == null ? null : mediaState.result.getUrl());
        state.putInt(VIDEO_DEFAULT, appliedVideoDefault);
        state.putInt(AUDIO_DEFAULT, appliedAudioDefault);
        if (binding != null) {
            state.putString(DRAFT, binding.etUrl.getText().toString());
            state.putInt(VIDEO_CHIP, binding.chipGroupVideo.getCheckedChipId());
            state.putInt(AUDIO_CHIP, binding.chipGroupAudio.getCheckedChipId());
            state.putInt(TYPE, binding.toggleType.getCheckedButtonId());
            state.putBoolean(ERROR, binding.inspectionError.getVisibility() == View.VISIBLE);
        }
    }

    @Override public void onDestroyView() {
        cancelInspection();
        viewRestored = false;
        binding.etUrl.removeTextChangedListener(draftWatcher);
        draftWatcher = null;
        binding = null;
        super.onDestroyView();
    }

    private void applyDefaults(boolean reset) {
        int video = DownloadDefaults.VIDEO.selected(requireContext());
        int audio = DownloadDefaults.AUDIO.selected(requireContext());
        if (reset || appliedVideoDefault != video) binding.chipGroupVideo.check(VIDEO_CHIPS[video]);
        if (reset || appliedAudioDefault != audio) binding.chipGroupAudio.check(AUDIO_CHIPS[audio]);
        appliedVideoDefault = video;
        appliedAudioDefault = audio;
    }

    private void submitInput() {
        String url = binding.etUrl.getText().toString().trim();
        if (!LinkInspection.isValid(url)) {
            binding.etUrl.setError(getString(R.string.error_empty_url));
            return;
        }
        inspect(url);
    }

    public void setUrlAndInspect(String url) {
        if (url == null || !LinkInspection.isValid(url)) return;
        pendingUrl = url;
        if (viewRestored) inspect(url);
    }

    public void showInspectedLink(String url, MediaInfo media) {
        if (media == null || !viewRestored) return;
        prepareResult(url);
        displayMedia(media);
    }

    private void inspect(String url) {
        prepareResult(url);
        requestInspection(url);
    }

    private void requestInspection(String url) {
        pendingUrl = url;
        setLoading(true);
        int request = generation;
        inspection = LinkInspection.run(url, media -> {
            if (binding == null || request != generation) return;
            inspection = null;
            pendingUrl = null;
            setLoading(false);
            if (media == null) binding.inspectionError.setVisibility(View.VISIBLE);
            else displayMedia(media);
        });
    }

    private void prepareResult(String url) {
        cancelInspection();
        pendingUrl = null;
        mediaState.result = null;
        updatingInput = true;
        binding.etUrl.setText(url);
        binding.etUrl.setSelection(binding.etUrl.length());
        updatingInput = false;
        binding.etUrl.setError(null);
        requireContext().getSystemService(InputMethodManager.class)
                .hideSoftInputFromWindow(binding.etUrl.getWindowToken(), 0);
        binding.etUrl.clearFocus();
        binding.cardClipboardBanner.setVisibility(View.GONE);
        binding.cardMediaInfo.setVisibility(View.GONE);
        binding.inspectionError.setVisibility(View.GONE);
        setLoading(false);
        binding.btnToggleVideo.setEnabled(true);
        binding.toggleType.check(R.id.btn_toggle_video);
        applyDefaults(true);
    }

    private void cancelInspection() {
        generation++;
        if (inspection != null) inspection.cancel(true);
        inspection = null;
    }

    private void setLoading(boolean loading) {
        binding.layoutLoading.setVisibility(loading ? View.VISIBLE : View.GONE);
        binding.btnInspect.setEnabled(!loading);
    }

    private void showType(int id) {
        boolean audio = id == R.id.btn_toggle_audio;
        binding.scrollVideoQualities.setVisibility(audio ? View.GONE : View.VISIBLE);
        binding.scrollAudioQualities.setVisibility(audio ? View.VISIBLE : View.GONE);
    }

    private void displayMedia(MediaInfo info) {
        mediaState.result = info;
        binding.tvMediaTitle.setText(info.getTitle());
        binding.tvMediaDetails.setText(info.getPlatform() + " · " + info.getAuthor());
        long duration = info.getDurationSeconds();
        binding.tvDuration.setVisibility(duration > 0 ? View.VISIBLE : View.GONE);
        if (duration > 0) binding.tvDuration.setText(FormatUtils.formatDuration(duration));
        boolean videoAvailable = !info.getVideoFormats().isEmpty();
        binding.btnToggleVideo.setEnabled(videoAvailable);
        if (!videoAvailable) binding.toggleType.check(R.id.btn_toggle_audio);
        int placeholder = videoAvailable ? R.drawable.ic_video : R.drawable.ic_audio;
        Glide.with(this).load(info.getThumbnailUrl())
                .placeholder(placeholder).fallback(placeholder).error(placeholder).centerCrop().into(binding.ivThumbnail);
        binding.cardMediaInfo.setVisibility(View.VISIBLE);
    }

    private int getSelectedTargetHeight() {
        int checkedId = binding.chipGroupVideo.getCheckedChipId();
        if (checkedId == R.id.chip_v_1080) return 1080;
        if (checkedId == R.id.chip_v_720) return 720;
        if (checkedId == R.id.chip_v_480) return 480;
        return 2160;
    }

    private String getSelectedVideoQualityLabel() {
        int checkedId = binding.chipGroupVideo.getCheckedChipId();
        if (checkedId == R.id.chip_v_1080) return "1080p HD";
        if (checkedId == R.id.chip_v_720) return "720p HD";
        if (checkedId == R.id.chip_v_480) return "480p SD";
        return "Best Available";
    }

    private String[] getSelectedAudioSpec() {
        int checkedId = binding.chipGroupAudio.getCheckedChipId();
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
        MediaInfo currentMediaInfo = mediaState.result;
        if (currentMediaInfo == null) {
            Toast.makeText(requireContext(), "No media selected", Toast.LENGTH_SHORT).show();
            return;
        }
        if (Build.VERSION.SDK_INT < 29 && DownloadStorage.selectedFolder(requireContext()) == null
                && ContextCompat.checkSelfPermission(requireContext(), Manifest.permission.WRITE_EXTERNAL_STORAGE)
                    != PackageManager.PERMISSION_GRANTED) {
            legacyStorage.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE);
            return;
        }

        boolean isAudio = binding.toggleType.getCheckedButtonId() == R.id.btn_toggle_audio;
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

        if (getActivity() instanceof MainActivity) {
            ((MainActivity) getActivity()).navigateToDownloads();
        }
    }
}
