package com.lastwave.samples;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import com.lastwave.skin.api.SkinCode;
import com.lastwave.skin.api.SkinEvent;
import com.lastwave.skin.api.SkinFrame;
import com.lastwave.skin.api.SkinHost;

/** A Lissajous figure: its two frequencies come from the song, the beat makes it swell, and it turns slowly while playing. */
public final class LissajousSkin implements SkinCode {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private SkinHost host;
    private int a = 3;
    private int b = 2;

    @Override public void onStart(SkinHost host) {
        this.host = host;
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(Math.max(2f, host.width() / 160f));
        paint.setStrokeJoin(Paint.Join.ROUND);
        paint.setColor(0xFF7FE0FF);
    }

    @Override public void onEvent(SkinEvent event) {
        if (event.type == SkinEvent.SONG) {
            int h = (event.title + event.artist).hashCode();
            a = 1 + Math.abs(h % 5);
            b = 1 + Math.abs((h / 7) % 4);
            if (a == b) b++;
            host.setText("ratio", a + " : " + b);
        } else if (event.type == SkinEvent.TOUCH && event.tap) {
            host.runAction("play");
        }
    }

    @Override public void onDraw(Canvas canvas, SkinFrame frame) {
        float cx = canvas.getWidth() / 2f, cy = canvas.getHeight() / 2f;
        float r = Math.min(cx, cy) * (0.78f + 0.14f * frame.beat);
        double turn = frame.positionMs / 4000.0;
        path.rewind();
        for (int i = 0; i <= 720; i++) {
            double t = i * Math.PI / 360.0;
            float x = cx + (float) Math.sin(a * t + turn) * r;
            float y = cy + (float) Math.sin(b * t) * r;
            if (i == 0) path.moveTo(x, y); else path.lineTo(x, y);
        }
        canvas.drawPath(path, paint);
    }
}
