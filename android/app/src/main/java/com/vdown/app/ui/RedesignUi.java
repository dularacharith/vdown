package com.vdown.app.ui;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.View;
import androidx.annotation.ColorInt;
import com.google.android.material.color.MaterialColors;

public final class RedesignUi {
    private RedesignUi() {}

    public static int dp(Context context, float dp) {
        return Math.round(dp * context.getResources().getDisplayMetrics().density);
    }

    @ColorInt
    public static int color(View view, int attr) {
        return MaterialColors.getColor(view, attr);
    }

    public static GradientDrawable shape(View view, @ColorInt int color, int radius) {
        GradientDrawable background = new GradientDrawable();
        background.setColor(color);
        background.setCornerRadius(dp(view.getContext(), radius));
        return background;
    }

    public static RippleDrawable ripple(View view, int fill, int ink, int radius) {
        return new RippleDrawable(ColorStateList.valueOf((ink & 0x00FFFFFF) | 0x22000000),
                shape(view, fill, radius), shape(view, 0xFFFFFFFF, radius));
    }

}
