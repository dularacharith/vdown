package com.vdown.app.utils;

import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import com.google.gson.Gson;
import com.google.gson.JsonParseException;
import com.google.gson.reflect.TypeToken;
import com.vdown.app.data.MediaEntry;
import java.io.File;
import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public final class MediaLibrary {
    private static final Gson GSON = new Gson();
    private static final Type ENTRIES = new TypeToken<ArrayList<MediaEntry>>() {}.getType();
    private static final String KEY = "completed";

    private MediaLibrary() {}

    private static SharedPreferences store(Context context) {
        return context.getSharedPreferences("vdown_download_history", Context.MODE_PRIVATE);
    }

    private static List<MediaEntry> history(Context context) {
        try {
            List<MediaEntry> result = GSON.fromJson(store(context).getString(KEY, "[]"), ENTRIES);
            return result != null ? result : new ArrayList<>();
        } catch (JsonParseException ignored) {
            return new ArrayList<>();
        }
    }

    public static synchronized void record(Context context, MediaEntry entry) {
        List<MediaEntry> history = history(context);
        history.removeIf(previous -> previous.location().equals(entry.location()));
        history.add(0, entry);
        store(context).edit().putString(KEY, GSON.toJson(history, ENTRIES)).apply();
    }

    public static Snapshot read(Context context) {
        List<MediaEntry> history = history(context);
        List<MediaEntry> available = new ArrayList<>();
        Set<String> recordedLocations = new HashSet<>();
        Set<String> managedNames = new HashSet<>();
        for (MediaEntry entry : history) {
            recordedLocations.add(entry.location());
            if (!isPresent(context, entry)) continue;
            available.add(entry);
            Uri uri = Uri.parse(entry.location());
            if ("media".equals(uri.getAuthority())) managedNames.add(entry.name());
        }
        for (File file : FileUtils.getLibraryFiles()) {
            if (recordedLocations.contains(file.getAbsolutePath()) || managedNames.contains(file.getName())) continue;
            String name = file.getName();
            MediaEntry entry = new MediaEntry(file.getAbsolutePath(), name,
                    FileUtils.mimeType(name, FileUtils.isAudioFile(file)), file.length(), file.lastModified());
            available.add(entry);
            history.add(entry);
        }
        Comparator<MediaEntry> newestFirst = Comparator.comparingLong(MediaEntry::savedAt).reversed();
        available.sort(newestFirst);
        history.sort(newestFirst);
        return new Snapshot(Collections.unmodifiableList(available), Collections.unmodifiableList(history));
    }

    private static boolean isPresent(Context context, MediaEntry entry) {
        if (!entry.location().startsWith("content:")) return new File(entry.location()).isFile();
        try (Cursor cursor = context.getContentResolver().query(Uri.parse(entry.location()),
                new String[]{"_display_name"}, null, null, null)) {
            return cursor != null && cursor.moveToFirst();
        } catch (RuntimeException ignored) {
            return false;
        }
    }

    public record Snapshot(List<MediaEntry> available, List<MediaEntry> history) {}
}
