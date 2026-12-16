package com.vdown.app.utils;

import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.media.MediaScannerConnection;
import android.net.Uri;
import android.os.Environment;
import android.provider.DocumentsContract;
import android.webkit.MimeTypeMap;
import android.widget.Toast;
import androidx.core.content.FileProvider;
import com.vdown.app.R;
import com.vdown.app.data.MediaEntry;
import java.io.File;
import java.io.IOException;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

public final class FileUtils {
    private FileUtils() {}

    private static File defaultFolder() {
        return new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "vdown");
    }

    public static File createUniqueFile(String baseName, String extension) throws IOException {
        File dir = defaultFolder();
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IOException("Could not create Downloads/vdown");
        }
        String name = FormatUtils.sanitizeFilename(baseName);
        File target = new File(dir, name + "." + extension);
        for (int i = 1; !target.createNewFile(); i++) {
            target = new File(dir, name + "_" + i + "." + extension);
        }
        return target;
    }

    public static void scanMediaFile(Context context, File file) {
        MediaScannerConnection.scanFile(context.getApplicationContext(),
                new String[]{file.getAbsolutePath()}, null, null);
    }

    public static List<File> getLibraryFiles() {
        File[] files = defaultFolder().listFiles(file -> {
            String lower = file.getName().toLowerCase(Locale.ROOT);
            return file.isFile() && (lower.endsWith(".mp4") || lower.endsWith(".mkv") || lower.endsWith(".webm")
                    || isAudioName(lower));
        });
        return files == null ? java.util.Collections.emptyList() : Arrays.asList(files);
    }

    public static boolean isAudioFile(File file) {
        return isAudioName(file.getName().toLowerCase(Locale.ROOT));
    }

    private static boolean isAudioName(String name) {
        return name.endsWith(".mp3") || name.endsWith(".flac") || name.endsWith(".m4a")
                || name.endsWith(".wav") || name.endsWith(".opus") || name.endsWith(".aac")
                || name.endsWith(".ogg");
    }

    public static String mimeType(String name, boolean audio) {
        int dot = name.lastIndexOf('.');
        String extension = dot < 0 ? "" : name.substring(dot + 1).toLowerCase(Locale.ROOT);
        String type = MimeTypeMap.getSingleton().getMimeTypeFromExtension(extension);
        if (type != null && type.startsWith(audio ? "audio/" : "video/")) return type;
        return audio ? "audio/mpeg" : "video/mp4";
    }

    public static Uri getFileUri(Context context, File file) {
        return FileProvider.getUriForFile(context, context.getPackageName() + ".fileprovider", file);
    }

    public static boolean delete(Context context, MediaEntry entry) {
        if (!entry.location().startsWith("content:")) return new File(entry.location()).delete();
        Uri uri = Uri.parse(entry.location());
        try {
            if (DocumentsContract.isDocumentUri(context, uri)) {
                return DocumentsContract.deleteDocument(context.getContentResolver(), uri);
            }
            return context.getContentResolver().delete(uri, null, null) > 0;
        } catch (Exception ignored) {
            return false;
        }
    }

    public static void shareMedia(Context context, MediaEntry entry) {
        launchChooser(context, entry, true);
    }

    public static void openMedia(Context context, MediaEntry entry) {
        launchChooser(context, entry, false);
    }

    private static void launchChooser(Context context, MediaEntry entry, boolean share) {
        try {
            Uri uri = entry.contentUri(context);
            Intent action = new Intent(share ? Intent.ACTION_SEND : Intent.ACTION_VIEW);
            if (share) {
                action.setType(entry.mimeType());
                action.putExtra(Intent.EXTRA_STREAM, uri);
            } else {
                action.setDataAndType(uri, entry.mimeType());
                if (context.getPackageManager().queryIntentActivities(action, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY).isEmpty()) {
                    Toast.makeText(context, R.string.no_media_player, Toast.LENGTH_SHORT).show();
                    return;
                }
            }
            action.setClipData(ClipData.newUri(context.getContentResolver(), entry.name(), uri));
            action.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            context.startActivity(Intent.createChooser(action,
                    context.getString(share ? R.string.btn_share : R.string.choose_player)));
        } catch (ActivityNotFoundException | IllegalArgumentException | SecurityException e) {
            Toast.makeText(context, R.string.media_unavailable, Toast.LENGTH_SHORT).show();
        }
    }
}
