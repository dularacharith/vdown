package com.vdown.app.ui.player;

import android.app.Dialog;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.LayoutInflater;
import android.view.SurfaceHolder;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.SeekBar;
import androidx.annotation.NonNull;
import androidx.fragment.app.DialogFragment;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.databinding.DialogMediaPreviewBinding;
import com.vdown.app.utils.FileUtils;
import com.vdown.app.utils.FormatUtils;

public class MediaPreviewDialog extends DialogFragment implements SurfaceHolder.Callback {
    public static final String TAG = "media_preview";
    private static final String POSITION = "position";
    private static final String PLAYING = "playing";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (!prepared || player == null) return;
            int current = player.getCurrentPosition();
            if (!seeking) binding.previewProgress.setProgress(current);
            binding.previewTime.setText(getString(R.string.preview_time, FormatUtils.formatDuration(current / 1000),
                    FormatUtils.formatDuration(player.getDuration() / 1000)));
            handler.postDelayed(this, 300);
        }
    };
    private DialogMediaPreviewBinding binding;
    private MediaEntry entry;
    private MediaPlayer player;
    private SurfaceHolder surface;
    private boolean prepared;
    private boolean seeking;
    private boolean playWhenReady = true;
    private int position;

    public static MediaPreviewDialog forEntry(MediaEntry entry) {
        Bundle args = new Bundle();
        args.putString("location", entry.location());
        args.putString("name", entry.name());
        args.putString("mime", entry.mimeType());
        MediaPreviewDialog dialog = new MediaPreviewDialog();
        dialog.setArguments(args);
        return dialog;
    }

    @NonNull @Override public Dialog onCreateDialog(Bundle state) {
        Bundle args = requireArguments();
        entry = new MediaEntry(args.getString("location"), args.getString("name"), args.getString("mime"), 0, 0);
        if (state != null) {
            position = state.getInt(POSITION);
            playWhenReady = state.getBoolean(PLAYING, true);
        }
        binding = DialogMediaPreviewBinding.inflate(LayoutInflater.from(requireContext()));
        binding.previewName.setText(entry.title());
        binding.previewClose.setOnClickListener(view -> dismiss());
        binding.previewOpen.setOnClickListener(view -> {
            playWhenReady = false;
            if (prepared && player != null) {
                player.pause();
                updatePlay();
            }
            FileUtils.openMedia(requireContext(), entry);
        });
        binding.previewPlay.setOnClickListener(view -> {
            if (!prepared || player == null) return;
            playWhenReady = !player.isPlaying();
            if (playWhenReady) startIfReady();
            else player.pause();
            updatePlay();
        });
        binding.previewProgress.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar bar, int value, boolean fromUser) {
                if (fromUser && prepared && player != null && !seeking) player.seekTo(value);
            }
            @Override public void onStartTrackingTouch(SeekBar bar) { seeking = true; }
            @Override public void onStopTrackingTouch(SeekBar bar) {
                seeking = false;
                if (prepared && player != null) player.seekTo(bar.getProgress());
            }
        });
        if (entry.isAudio()) {
            binding.previewSurface.setVisibility(View.GONE);
            binding.previewCover.setImageResource(R.drawable.ic_audio);
        } else {
            binding.previewSurface.getHolder().addCallback(this);
        }
        return new MaterialAlertDialogBuilder(requireContext()).setView(binding.getRoot()).create();
    }

    @Override public void onStart() {
        super.onStart();
        load();
    }

    private void load() {
        prepared = false;
        binding.previewPlay.setEnabled(false);
        binding.previewProgress.setEnabled(false);
        binding.previewStatus.setText(R.string.preview_loading);
        binding.previewStatus.setVisibility(View.VISIBLE);
        binding.previewCover.setVisibility(View.VISIBLE);
        try {
            player = new MediaPlayer();
            player.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(entry.isAudio() ? AudioAttributes.CONTENT_TYPE_MUSIC
                            : AudioAttributes.CONTENT_TYPE_MOVIE).build());
            if (surface != null) player.setDisplay(surface);
            if (entry.location().startsWith("content:")) {
                player.setDataSource(requireContext(), entry.contentUri(requireContext()));
            } else {
                player.setDataSource(entry.location());
            }
            player.setOnVideoSizeChangedListener((media, width, height) -> {
                if (media == player && width > 0 && height > 0) fitVideo(width, height);
            });
            player.setOnPreparedListener(media -> {
                if (media != player) return;
                prepared = true;
                if (position > 0) media.seekTo(position);
                binding.previewPlay.setEnabled(true);
                binding.previewProgress.setEnabled(true);
                binding.previewProgress.setMax(Math.max(0, media.getDuration()));
                binding.previewStatus.setVisibility(View.GONE);
                startIfReady();
                tick.run();
            });
            player.setOnCompletionListener(media -> {
                if (media != player) return;
                playWhenReady = false;
                media.seekTo(0);
                updatePlay();
            });
            player.setOnInfoListener((media, what, extra) -> {
                if (media == player && !entry.isAudio() && what == MediaPlayer.MEDIA_INFO_VIDEO_RENDERING_START) {
                    binding.previewCover.setVisibility(View.GONE);
                }
                return false;
            });
            player.setOnErrorListener((media, what, extra) -> {
                if (media == player) error();
                return true;
            });
            player.prepareAsync();
        } catch (Exception e) {
            error();
        }
    }

    private void fitVideo(int width, int height) {
        View display = binding.previewDisplay;
        if (display.getWidth() == 0 || display.getHeight() == 0) return;
        float ratio = Math.min((float) display.getWidth() / width, (float) display.getHeight() / height);
        FrameLayout.LayoutParams params = (FrameLayout.LayoutParams) binding.previewSurface.getLayoutParams();
        params.width = Math.round(width * ratio);
        params.height = Math.round(height * ratio);
        binding.previewSurface.setLayoutParams(params);
    }

    private void startIfReady() {
        if (!prepared || player == null) return;
        if (playWhenReady && (entry.isAudio() || surface != null)) player.start();
        updatePlay();
    }

    private void updatePlay() {
        boolean playing = prepared && player != null && player.isPlaying();
        binding.previewPlay.setImageResource(playing ? R.drawable.ic_pause : R.drawable.ic_play);
        binding.previewPlay.setContentDescription(getString(playing ? R.string.preview_pause : R.string.btn_play));
    }

    private void error() {
        release();
        binding.previewStatus.setText(R.string.preview_failed);
        binding.previewStatus.setVisibility(View.VISIBLE);
        binding.previewCover.setVisibility(View.VISIBLE);
        binding.previewPlay.setEnabled(false);
        binding.previewProgress.setEnabled(false);
        updatePlay();
    }

    @Override public void surfaceCreated(@NonNull SurfaceHolder holder) {
        surface = holder;
        if (player != null) player.setDisplay(holder);
        startIfReady();
    }

    @Override public void surfaceChanged(@NonNull SurfaceHolder holder, int format, int width, int height) {}

    @Override public void surfaceDestroyed(@NonNull SurfaceHolder holder) {
        if (player != null) {
            if (prepared) player.pause();
            player.setDisplay(null);
        }
        surface = null;
    }

    @Override public void onSaveInstanceState(@NonNull Bundle state) {
        super.onSaveInstanceState(state);
        state.putInt(POSITION, prepared && player != null ? player.getCurrentPosition() : position);
        state.putBoolean(PLAYING, playWhenReady);
    }

    @Override public void onStop() {
        if (prepared && player != null) position = player.getCurrentPosition();
        release();
        super.onStop();
    }

    @Override public void onDestroyView() {
        release();
        binding.previewSurface.getHolder().removeCallback(this);
        surface = null;
        super.onDestroyView();
        binding = null;
    }

    private void release() {
        handler.removeCallbacks(tick);
        if (player != null) player.release();
        player = null;
        prepared = false;
    }
}
