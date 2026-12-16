package com.vdown.app.ui;

import android.animation.ValueAnimator;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.util.AttributeSet;
import android.view.Gravity;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import androidx.appcompat.widget.AppCompatImageButton;
import com.vdown.app.R;
import java.util.function.IntConsumer;

public class NavigationDock extends FrameLayout {
    private final AppCompatImageButton[] buttons = new AppCompatImageButton[4];
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final int dockColor;
    private final int iconColor;
    private final int selectionColor;
    private final float radius;
    private int selected;
    private float center;
    private ValueAnimator animator;

    public NavigationDock(Context context, AttributeSet attrs) {
        super(context, attrs);
        dockColor = RedesignUi.color(this, R.attr.vdownDock);
        iconColor = RedesignUi.color(this, R.attr.vdownDockIcon);
        selectionColor = RedesignUi.color(this, R.attr.vdownSelection);
        radius = RedesignUi.dp(context, 23);
        setBackground(RedesignUi.shape(this, dockColor, 32));
        setLayoutDirection(LAYOUT_DIRECTION_LTR);

        int[] labels = {R.string.nav_home, R.string.nav_downloads, R.string.nav_library, R.string.nav_settings};
        int[] icons = {R.drawable.ic_nav_home, R.drawable.ic_nav_downloads,
                R.drawable.ic_nav_library, R.drawable.ic_nav_settings};
        int[] ids = {R.id.nav_home, R.id.nav_downloads, R.id.nav_library, R.id.nav_settings};
        LinearLayout tabs = new LinearLayout(context);
        tabs.setGravity(Gravity.CENTER);
        addView(tabs, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));
        int touchHeight = RedesignUi.dp(context, 56);
        for (int i = 0; i < buttons.length; i++) {
            AppCompatImageButton button = new AppCompatImageButton(context);
            button.setId(ids[i]);
            button.setScaleType(ImageView.ScaleType.CENTER);
            button.setImageResource(icons[i]);
            button.setBackground(RedesignUi.ripple(button, Color.TRANSPARENT, iconColor, 28));
            button.setContentDescription(context.getString(labels[i]));
            button.setTooltipText(context.getString(labels[i]));
            tabs.addView(button, new LinearLayout.LayoutParams(0, touchHeight, 1));
            buttons[i] = button;
        }
        addOnLayoutChangeListener((view, left, top, right, bottom, oldLeft, oldTop, oldRight, oldBottom) -> {
            if (right - left != oldRight - oldLeft) select(selected, false);
        });
    }

    public void setOnDestinationSelected(IntConsumer listener) {
        for (int i = 0; i < buttons.length; i++) {
            int index = i;
            buttons[i].setOnClickListener(view -> listener.accept(index));
        }
    }

    public void select(int index, boolean animate) {
        selected = index;
        for (int i = 0; i < buttons.length; i++) buttons[i].setSelected(i == index);
        if (animator != null) animator.cancel();
        if (getWidth() == 0) return;

        float target = buttonCenter(buttons[index]);
        if (!animate || !ValueAnimator.areAnimatorsEnabled() || center == 0 || center == target) {
            moveIndicator(target);
            return;
        }
        animator = ValueAnimator.ofFloat(center, target);
        animator.setDuration(220);
        animator.setInterpolator(new DecelerateInterpolator());
        animator.addUpdateListener(value -> moveIndicator((float) value.getAnimatedValue()));
        animator.start();
    }

    private float buttonCenter(View button) {
        return button.getLeft() + button.getWidth() / 2f;
    }

    private void moveIndicator(float position) {
        center = position;
        for (AppCompatImageButton button : buttons) {
            int color = Math.abs(buttonCenter(button) - center) < radius ? dockColor : iconColor;
            button.setImageTintList(ColorStateList.valueOf(color));
        }
        invalidate();
    }

    @Override
    protected void dispatchDraw(Canvas canvas) {
        paint.setColor(selectionColor);
        canvas.drawCircle(center, getHeight() / 2f, radius, paint);
        super.dispatchDraw(canvas);
    }

    @Override
    protected void onDetachedFromWindow() {
        if (animator != null) animator.cancel();
        super.onDetachedFromWindow();
    }
}
