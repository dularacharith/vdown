package com.vdown.app;

import android.app.Application;
import com.vdown.app.utils.NotificationUtils;

public class VDownApplication extends Application {
    @Override
    public void onCreate() {
        super.onCreate();
        NotificationUtils.createNotificationChannels(this);
    }
}
