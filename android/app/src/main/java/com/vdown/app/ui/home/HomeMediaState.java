package com.vdown.app.ui.home;

import androidx.lifecycle.ViewModel;
import com.vdown.app.data.MediaInfo;

public class HomeMediaState extends ViewModel {
    MediaInfo result;
    MediaInfo shortcutResult;

    public MediaInfo takeShortcutResult() {
        MediaInfo media = shortcutResult;
        shortcutResult = null;
        return media;
    }
}
