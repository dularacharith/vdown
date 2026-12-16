package com.vdown.app.utils;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.DocumentsContract;
import android.provider.MediaStore;
import androidx.annotation.RequiresApi;
import com.vdown.app.data.MediaEntry;
import com.vdown.app.ui.AppTheme;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;

public final class DownloadStorage {
    private static final String TREE = "download_folder_tree";
    private static final String LABEL = "download_folder_label";

    private DownloadStorage() {}

    public static Uri selectedFolder(Context context) {
        String value = AppTheme.preferences(context).getString(TREE, null);
        return value == null ? null : Uri.parse(value);
    }

    public static String folderLabel(Context context) {
        return AppTheme.preferences(context).getString(LABEL, "Downloads/vdown");
    }

    public static void selectFolder(Context context, Uri tree) {
        if (tree == null) {
            AppTheme.preferences(context).edit().remove(TREE).remove(LABEL).apply();
            return;
        }
        ContentResolver resolver = context.getContentResolver();
        resolver.takePersistableUriPermission(tree,
                Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        String id = DocumentsContract.getTreeDocumentId(tree);
        String label = id;
        Uri folder = DocumentsContract.buildDocumentUriUsingTree(tree, id);
        try (Cursor cursor = resolver.query(folder,
                new String[]{DocumentsContract.Document.COLUMN_DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst() && cursor.getString(0) != null) label = cursor.getString(0);
        } catch (RuntimeException ignored) {
            // A provider without display metadata can still grant access to the folder.
        }
        AppTheme.preferences(context).edit().putString(TREE, tree.toString()).putString(LABEL, label).apply();
    }

    public static Destination create(Context context, Uri tree, String title, String extension, boolean audio)
            throws IOException {
        extension = extension.replaceAll("[^a-zA-Z0-9]", "");
        if (extension.isEmpty() || extension.length() > 8) extension = audio ? "mp3" : "mp4";
        String name = FormatUtils.sanitizeFilename(title) + "." + extension;
        String mime = FileUtils.mimeType(name, audio);
        ContentResolver resolver = context.getContentResolver();
        if (tree != null) {
            Uri folder = DocumentsContract.buildDocumentUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree));
            Uri document = DocumentsContract.createDocument(resolver, folder, mime, name);
            if (document == null) throw new IOException("The selected folder could not create a file");
            return new Destination(context, document, null, name, mime, false, true);
        }
        if (Build.VERSION.SDK_INT >= 29) return createInDownloads(context, name, mime);
        File file = FileUtils.createUniqueFile(title, extension);
        return new Destination(context, null, file, file.getName(), mime, false, false);
    }

    @RequiresApi(29)
    private static Destination createInDownloads(Context context, String name, String mime) throws IOException {
        ContentValues values = new ContentValues();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
        values.put(MediaStore.MediaColumns.MIME_TYPE, mime);
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/vdown");
        values.put(MediaStore.MediaColumns.IS_PENDING, 1);
        Uri uri = context.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
        if (uri == null) throw new IOException("Could not create a file in Downloads");
        return new Destination(context, uri, null, name, mime, true, false);
    }

    public static final class Destination implements AutoCloseable {
        private final Context context;
        private final Uri uri;
        private final File file;
        private final String name;
        private final String mime;
        private final boolean pendingMediaStore;
        private final boolean document;
        private boolean saved;

        private Destination(Context context, Uri uri, File file, String name, String mime,
                boolean pendingMediaStore, boolean document) {
            this.context = context;
            this.uri = uri;
            this.file = file;
            this.name = name;
            this.mime = mime;
            this.pendingMediaStore = pendingMediaStore;
            this.document = document;
        }

        public OutputStream open() throws IOException {
            if (file != null) return new FileOutputStream(file);
            OutputStream stream = context.getContentResolver().openOutputStream(uri, "w");
            if (stream == null) throw new IOException("Could not write to the selected folder");
            return stream;
        }

        public MediaEntry finish(long size) throws IOException {
            ContentResolver resolver = context.getContentResolver();
            if (pendingMediaStore) {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.IS_PENDING, 0);
                if (resolver.update(uri, values, null, null) == 0) throw new IOException("Could not publish the download");
            }
            if (file != null) FileUtils.scanMediaFile(context, file);
            String finalName = name;
            if (uri != null) {
                try (Cursor cursor = resolver.query(uri, new String[]{"_display_name"}, null, null, null)) {
                    if (cursor != null && cursor.moveToFirst() && cursor.getString(0) != null) finalName = cursor.getString(0);
                } catch (RuntimeException ignored) {
                    // A display-name lookup is optional after the bytes have been saved.
                }
            }
            saved = true;
            return new MediaEntry(uri == null ? file.getAbsolutePath() : uri.toString(),
                    finalName, mime, size, System.currentTimeMillis());
        }

        @Override public void close() {
            if (saved) return;
            try {
                if (file != null) file.delete();
                else if (document) DocumentsContract.deleteDocument(context.getContentResolver(), uri);
                else context.getContentResolver().delete(uri, null, null);
            } catch (Exception ignored) {
                // The provider may have revoked access before cleanup.
            }
        }
    }
}
