package com.vdown.app.ui;

import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.drawable.Drawable;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import androidx.annotation.NonNull;
import androidx.core.view.OneShotPreDrawListener;
import androidx.lifecycle.ViewModel;

public final class ThemeReveal extends ViewModel {
    private Bitmap previous;

    public void capture(View shell) {
        if (!ValueAnimator.areAnimatorsEnabled() || shell.getWidth() == 0 || shell.getHeight() == 0) return;
        float scale = Math.min(1f, 1200f / Math.max(shell.getWidth(), shell.getHeight()));
        previous = Bitmap.createBitmap(Math.max(1, Math.round(shell.getWidth() * scale)),
                Math.max(1, Math.round(shell.getHeight() * scale)), Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(previous);
        canvas.scale(scale, scale);
        shell.draw(canvas);
    }

    public void reveal(View shell) {
        Bitmap snapshot = previous;
        previous = null;
        if (snapshot == null || !ValueAnimator.areAnimatorsEnabled()) return;
        OneShotPreDrawListener.add(shell, () -> {
            Snapshot overlay = new Snapshot(snapshot);
            overlay.setBounds(0, 0, shell.getWidth(), shell.getHeight());
            shell.getOverlay().add(overlay);
            ValueAnimator animation = ValueAnimator.ofFloat(0f, 1f);
            animation.setDuration(360);
            animation.setInterpolator(new DecelerateInterpolator());
            animation.addUpdateListener(value -> {
                overlay.progress = (float) value.getAnimatedValue();
                overlay.invalidateSelf();
            });
            animation.addListener(new android.animation.AnimatorListenerAdapter() {
                @Override public void onAnimationEnd(android.animation.Animator animator) {
                    shell.getOverlay().remove(overlay);
                }
            });
            animation.start();
        });
    }

    private static final class Snapshot extends Drawable {
        private final Bitmap image;
        private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
        private float progress;

        Snapshot(Bitmap image) { this.image = image; }

        @Override public void draw(@NonNull Canvas canvas) {
            int state = canvas.save();
            canvas.clipRect(0, getBounds().height() * progress, getBounds().width(), getBounds().height());
            canvas.drawBitmap(image, null, getBounds(), paint);
            canvas.restoreToCount(state);
        }

        @Override public void setAlpha(int alpha) { paint.setAlpha(alpha); }
        @Override public void setColorFilter(ColorFilter filter) { paint.setColorFilter(filter); }
        @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
    }
}
