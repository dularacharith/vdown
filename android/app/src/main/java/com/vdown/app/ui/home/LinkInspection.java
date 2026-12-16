package com.vdown.app.ui.home;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import com.vdown.app.data.MediaInfo;
import com.vdown.app.engine.ExtractionEngine;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import okhttp3.HttpUrl;

public final class LinkInspection {
    private static final Pattern SHARED_URL = Pattern.compile("https?://[^\\s<>\\\"\\u201c\\u201d]+",
            Pattern.CASE_INSENSITIVE);
    private static final ExecutorService WORKER = Executors.newFixedThreadPool(2);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private LinkInspection() {}

    public static boolean isValid(String url) {
        return (url.regionMatches(true, 0, "https://", 0, 8)
                || url.regionMatches(true, 0, "http://", 0, 7))
                && url.chars().noneMatch(Character::isWhitespace)
                && HttpUrl.parse(url) != null;
    }

    public static String findUrl(CharSequence text) {
        if (text == null) return null;
        Matcher matcher = SHARED_URL.matcher(text);
        while (matcher.find()) {
            String url = matcher.group().replaceFirst("[.,;!?]+$", "");
            if (url.endsWith(")") && url.indexOf('(') < 0) url = url.substring(0, url.length() - 1);
            if (isValid(url)) return url;
        }
        return null;
    }

    public static String clipboardText(Context context) {
        ClipboardManager clipboard = context.getSystemService(ClipboardManager.class);
        ClipData clip = clipboard == null ? null : clipboard.getPrimaryClip();
        if (clip == null || clip.getItemCount() == 0) return "";
        CharSequence text = clip.getItemAt(0).getText();
        return text == null ? "" : text.toString().trim();
    }

    static Future<?> run(String url, Callback callback) {
        return WORKER.submit(() -> {
            MediaInfo result = null;
            try {
                MediaInfo info = new ExtractionEngine().extract(url);
                if (info != null && (!info.getVideoFormats().isEmpty() || !info.getAudioFormats().isEmpty())) {
                    result = info;
                }
            } catch (Exception e) {
                Log.d("LinkInspection", "Inspection failed: " + e.getClass().getSimpleName());
            }
            MediaInfo media = result;
            if (!Thread.currentThread().isInterrupted()) MAIN.post(() -> callback.complete(media));
        });
    }

    interface Callback {
        void complete(MediaInfo media);
    }
}
