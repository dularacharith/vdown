package com.vdown.app.data;

import android.content.Context;
import android.net.Uri;
import com.vdown.app.utils.FileUtils;
import java.io.File;

public record MediaEntry(String location, String name, String mimeType, long size, long savedAt) {
    public boolean isAudio() {
        return mimeType.startsWith("audio/");
    }

    public String title() {
        int dot = name.lastIndexOf('.');
        return dot > 0 ? name.substring(0, dot) : name;
    }

    public Object thumbnailSource() {
        return location.startsWith("content:") ? Uri.parse(location) : new File(location);
    }

    public Uri contentUri(Context context) {
        return location.startsWith("content:") ? Uri.parse(location) : FileUtils.getFileUri(context, new File(location));
    }
}
