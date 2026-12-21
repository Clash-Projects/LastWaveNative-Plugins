package com.lastwave.samples;

import android.graphics.Canvas;
import android.graphics.Paint;
import com.lastwave.skin.api.SkinCode;
import com.lastwave.skin.api.SkinEvent;
import com.lastwave.skin.api.SkinFrame;
import com.lastwave.skin.api.SkinHost;

public final class ClockSkin implements SkinCode {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private SkinHost host;
    private long durationMs = 1;

    @Override public void onStart(SkinHost host) {
        this.host = host;
        paint.setStrokeWidth(host.width() / 40f);
        paint.setStrokeCap(Paint.Cap.ROUND);
    }

    @Override public void onEvent(SkinEvent event) {
        if (event.type == SkinEvent.SONG) {
            durationMs = Math.max(1, event.durationMs);
            host.setText("mood", event.artist.isEmpty() ? "" : "with " + event.artist);
        } else if (event.type == SkinEvent.TOUCH && event.tap) {
            host.runAction(event.x < 0.5f ? "previous" : "next");
        }
    }

    @Override public void onDraw(Canvas canvas, SkinFrame frame) {
        float cx = canvas.getWidth() / 2f, cy = canvas.getHeight() / 2f;
        float r = Math.min(cx, cy) * (0.8f + 0.1f * frame.beat);
        double angle = 2 * Math.PI * frame.positionMs / durationMs - Math.PI / 2;
        paint.setColor(0xFFFFFFFF);
        canvas.drawLine(cx, cy, cx + (float) Math.cos(angle) * r, cy + (float) Math.sin(angle) * r, paint);
    }
}
