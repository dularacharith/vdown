package com.vdown.app.ui;

import android.Manifest;
import android.animation.ValueAnimator;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.inputmethod.InputMethodManager;
import android.widget.ImageButton;
import androidx.activity.OnBackPressedCallback;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.fragment.app.Fragment;
import androidx.fragment.app.FragmentManager;
import androidx.fragment.app.FragmentTransaction;
import androidx.lifecycle.Lifecycle;
import androidx.lifecycle.ViewModelProvider;
import com.vdown.app.R;
import com.vdown.app.ui.downloads.DownloadsFragment;
import com.vdown.app.ui.home.HomeFragment;
import com.vdown.app.ui.home.AddLinkSheet;
import com.vdown.app.ui.home.LinkInspection;
import com.vdown.app.ui.home.HomeMediaState;
import com.vdown.app.ui.library.LibraryFragment;
import com.vdown.app.ui.library.MediaLibraryModel;
import com.vdown.app.ui.settings.SettingsFragment;

public class MainActivity extends AppCompatActivity {
    private static final int HOME = 0;
    private static final int DOWNLOADS = 1;
    private static final int LIBRARY = 2;
    private static final String TAB = "destination";

    private NavigationDock dock;
    private int selected = -1;
    private ThemeReveal themeReveal;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        AppTheme theme = AppTheme.current(this);
        setTheme(theme.style);
        super.onCreate(savedInstanceState);
        WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView())
                .setAppearanceLightNavigationBars(theme != AppTheme.AMOLED);
        setContentView(R.layout.activity_main);

        dock = findViewById(R.id.bottom_navigation);
        dock.setOnDestinationSelected(index -> showTab(index, true));
        ImageButton add = findViewById(R.id.add_link);
        int dockColor = RedesignUi.color(add, R.attr.vdownDock);
        int accent = RedesignUi.color(add, R.attr.vdownSelection);
        add.setBackground(RedesignUi.ripple(add, dockColor, accent, 26));
        add.setImageTintList(ColorStateList.valueOf(accent));
        add.setOnClickListener(view -> {
            if (getSupportFragmentManager().findFragmentByTag(AddLinkSheet.TAG) == null) {
                new AddLinkSheet().showNow(getSupportFragmentManager(), AddLinkSheet.TAG);
            }
        });

        View shell = findViewById(R.id.main_shell);
        ViewModelProvider models = new ViewModelProvider(this);
        themeReveal = models.get(ThemeReveal.class);
        models.get(MediaLibraryModel.class).refresh();
        View row = findViewById(R.id.dock_row);
        ViewCompat.setOnApplyWindowInsetsListener(shell, (view, insets) -> {
            row.setVisibility(insets.isVisible(WindowInsetsCompat.Type.ime()) ? View.GONE : View.VISIBLE);
            return insets;
        });

        showTab(savedInstanceState == null ? HOME : savedInstanceState.getInt(TAB, HOME), false);
        getSupportFragmentManager().setFragmentResultListener(AddLinkSheet.TAG, this, (key, result) -> shell.post(() -> {
            if (isFinishing() || isDestroyed()) return;
            hideKeyboard();
            HomeFragment home = (HomeFragment) showTab(HOME, true);
            String url = result.getString(AddLinkSheet.URL);
            var media = models.get(HomeMediaState.class).takeShortcutResult();
            if (media != null) home.showInspectedLink(url, media);
            else home.setUrlAndInspect(url);
        }));
        themeReveal.reveal(shell);
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override public void handleOnBackPressed() {
                if (selected != HOME) {
                    showTab(HOME, true);
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                    setEnabled(true);
                }
            }
        });
        if (savedInstanceState == null) {
            checkPermissions();
            handleIncomingIntent(getIntent());
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle state) {
        state.putInt(TAB, selected);
        super.onSaveInstanceState(state);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIncomingIntent(intent);
    }

    private Fragment showTab(int index, boolean animate) {
        FragmentManager manager = getSupportFragmentManager();
        Fragment target = manager.findFragmentByTag(tag(index));
        if (selected == index && target != null) return target;

        Fragment outgoing = manager.findFragmentByTag(tag(selected));
        if (outgoing != null && outgoing.getView() != null) {
            outgoing.requireView().animate().cancel();
            outgoing.requireView().setAlpha(1f);
        }
        if (selected >= 0) hideKeyboard();
        dock.select(index, animate);

        FragmentTransaction transaction = manager.beginTransaction().setReorderingAllowed(true);
        for (int i = 0; i < 4; i++) {
            Fragment other = manager.findFragmentByTag(tag(i));
            if (other != null && i != index) {
                transaction.hide(other).setMaxLifecycle(other, Lifecycle.State.STARTED);
            }
        }
        if (target == null) {
            target = switch (index) {
                case DOWNLOADS -> new DownloadsFragment();
                case LIBRARY -> new LibraryFragment();
                case 3 -> new SettingsFragment();
                default -> new HomeFragment();
            };
            transaction.add(R.id.fragment_container, target, tag(index));
        }
        transaction.show(target).setMaxLifecycle(target, Lifecycle.State.RESUMED).commitNow();
        selected = index;
        if (animate && ValueAnimator.areAnimatorsEnabled() && target.getView() != null) {
            View incoming = target.requireView();
            incoming.setAlpha(0f);
            incoming.animate().alpha(1f).setDuration(135).start();
        }
        return target;
    }

    private static String tag(int index) {
        return "tab:" + index;
    }

    public void navigateToDownloads() {
        ((DownloadsFragment) showTab(DOWNLOADS, true)).showActive();
    }

    public void navigateToLibrary(String location) {
        LibraryFragment library = (LibraryFragment) showTab(LIBRARY, true);
        library.reveal(location);
    }

    public void changeTheme(AppTheme theme) {
        if (theme == AppTheme.current(this) || isFinishing() || isDestroyed()) return;
        View shell = findViewById(R.id.main_shell);
        themeReveal.capture(shell);
        theme.save(this);
        shell.post(() -> {
            if (!isFinishing() && !isDestroyed()) recreate();
        });
    }

    private void hideKeyboard() {
        View focused = getCurrentFocus();
        if (focused != null) {
            getSystemService(InputMethodManager.class).hideSoftInputFromWindow(focused.getWindowToken(), 0);
            focused.clearFocus();
        }
    }

    private void handleIncomingIntent(Intent intent) {
        if (intent == null) return;
        String url = null;
        if (Intent.ACTION_SEND.equals(intent.getAction())) {
            url = LinkInspection.findUrl(intent.getCharSequenceExtra(Intent.EXTRA_TEXT));
            if (url == null) url = LinkInspection.findUrl(intent.getCharSequenceExtra(Intent.EXTRA_SUBJECT));
            if (url == null && intent.getClipData() != null && intent.getClipData().getItemCount() > 0) {
                url = LinkInspection.findUrl(intent.getClipData().getItemAt(0).getText());
            }
        } else if (Intent.ACTION_VIEW.equals(intent.getAction())) {
            url = LinkInspection.findUrl(intent.getDataString());
        }
        if (url != null) {
            Fragment sheet = getSupportFragmentManager().findFragmentByTag(AddLinkSheet.TAG);
            if (sheet instanceof AddLinkSheet) ((AddLinkSheet) sheet).dismiss();
            Fragment settings = getSupportFragmentManager().findFragmentByTag(tag(3));
            if (settings instanceof SettingsFragment) ((SettingsFragment) settings).dismissPicker();
            ((HomeFragment) showTab(HOME, true)).setUrlAndInspect(url);
        }
    }

    private void checkPermissions() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
                && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.POST_NOTIFICATIONS}, 101);
        }
    }
}
