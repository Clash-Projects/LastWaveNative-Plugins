package io.cairnlight;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import com.lastwave.skin.api.SkinCode;
import com.lastwave.skin.api.SkinEvent;
import com.lastwave.skin.api.SkinFrame;
import com.lastwave.skin.api.SkinHost;

/** A listening diorama until the listener takes over with a tap. */
public final class BeaconRun implements SkinCode {
    private enum Mode { LISTEN, RUN, FINISH }
    private static final int FLOOR = 80, HERO = 42;
    private static final int INK = 0xff243345, GOLD = 0xffffcb76, LIGHT = 0xffffedbf;
    private final Paint paint = new Paint();
    private final Paint lettering = new Paint(Paint.ANTI_ALIAS_FLAG);
    private Mode mode = Mode.LISTEN;
    private float altitude, velocity, distance, post = 220;
    private long lastFrame = -1;
    private boolean beatPending, cleared;
    private int score;
    private String tally = "0";

    @Override public void onStart(SkinHost host) {
        try { host.setFrameRate(24); } catch (LinkageError olderHost) { /* Use host cadence. */ }
        lettering.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        lettering.setTextSize(8);
        lettering.setColor(LIGHT);
    }

    @Override public void onEvent(SkinEvent event) {
        if (event.type == SkinEvent.PAUSE || event.type == SkinEvent.PLAY) {
            lastFrame = -1;
            beatPending = false;
        }
        if (event.type == SkinEvent.BEAT && mode == Mode.LISTEN && altitude == 0) beatPending = true;
        boolean tap = event.type == SkinEvent.TOUCH && event.touch == SkinEvent.UP && event.tap;
        boolean key = event.type == SkinEvent.KEY && event.key == SkinEvent.KEY_A && event.pressed;
        if (!tap && !key) return;
        if (mode != Mode.RUN) {
            mode = Mode.RUN;
            post = 220;
            score = 0;
            tally = "0";
            altitude = 0;
            cleared = false;
            beatPending = false;
        }
        if (altitude == 0) velocity = 114;
    }

    private void advance(float dt, boolean playing) {
        if (mode == Mode.FINISH) return;
        if (beatPending && playing && altitude == 0) velocity = 105;
        beatPending = false;
        velocity -= 285 * dt;
        altitude = Math.max(0, altitude + velocity * dt);
        if (altitude == 0) velocity = 0;
        float travel = dt * (mode == Mode.LISTEN ? 30 : 66 + Math.min(score, 16));
        distance = (distance + travel) % 1440;
        if (mode != Mode.RUN) return;
        post -= travel;
        if (post < HERO + 8 && post + 6 > HERO + 1 && altitude < 9) {
            mode = Mode.FINISH;
        } else if (!cleared && post + 6 <= HERO + 1) {
            tally = Integer.toString(++score);
            cleared = true;
        }
        if (post < -12) {
            post = 240 - (score % 3) * 15;
            cleared = false;
        }
    }

    @Override public void onDraw(Canvas canvas, SkinFrame frame) {
        float dt = lastFrame < 0 ? 0 : Math.max(0, Math.min(.065f, (frame.timeMs-lastFrame)/1000f));
        lastFrame = frame.timeMs;
        advance(dt, frame.playing);
        canvas.save();
        canvas.scale(canvas.getWidth()/240f, canvas.getHeight()/104f);
        drawCrossing(canvas);
        drawCourier(canvas);
        String hint = mode == Mode.LISTEN ? "BEAT HOP / TAP TO RUN"
                : mode == Mode.FINISH ? "TAP TO RETRY" : "TAP TO JUMP";
        box(canvas,4,4,mode == Mode.LISTEN ? 110 : 68,13,INK);
        canvas.drawText(hint,7,13,lettering);
        if (mode != Mode.LISTEN) {
            box(canvas,4,19,32,12,INK);
            canvas.drawText(tally,8,28,lettering);
        }
        canvas.restore();
    }

    private void drawCrossing(Canvas c) {
        int travel = (int)distance;
        for (int y = 0; y < FLOOR; y += 4) {
            int color = android.graphics.Color.rgb(71+y*2, 81+y, 118+y/5);
            box(c,0,y,240,4,color);
        }
        paint.setColor(GOLD);
        c.drawCircle(174,34,19,paint);
        box(c,157,39,46,2,0xffd89789);
        for (int x = 0; x < 240; x += 3) {
            int y = 43 + Math.abs((x + travel/8) % 60 - 30)/2;
            box(c,x,y,3,FLOOR-y,0xff927785);
        }
        for (int x = -(travel/3 % 48); x < 240; x += 48) {
            box(c,x,61,34,3,0xff83a595);
            box(c,x+2,64,29,6,0xff45616e);
            box(c,x+7,70,20,4,0xff45616e);
            box(c,x+12,74,9,5,0xff45616e);
            box(c,x+17,50,2,11,INK);
            box(c,x+17,50,9,4,0xffed9167);
        }
        box(c,0,FLOOR,240,24,INK);
        box(c,0,FLOOR,240,2,0xffc3d78e);
        box(c,0,FLOOR+2,240,3,0xff6d9d81);
        for (int x = -(travel % 16); x < 240; x += 16) {
            box(c,x,87,12,3,0xff37505a);
            box(c,x+5,92,9,2,0xff37505a);
        }
        if (mode != Mode.LISTEN) {
            int x = (int)post;
            box(c,x-2,FLOOR-3,10,3,0xffa85b56);
            box(c,x,FLOOR-8,6,6,0xffff8966);
            box(c,x+2,FLOOR-11,2,8,LIGHT);
        }
    }

    private void drawCourier(Canvas c) {
        int y = FLOOR - Math.round(altitude);
        box(c,HERO+3,y-18,5,2,INK);
        box(c,HERO+2,y-16,2,3,INK);
        box(c,HERO+7,y-16,2,3,INK);
        box(c,HERO,y-13,11,10,INK);
        box(c,HERO+1,y-12,9,6,GOLD);
        box(c,HERO+3,y-11,4,4,LIGHT);
        box(c,HERO+8,y-10,1,2,INK);
        box(c,HERO-2,y-6,12,2,0xffed7457);
        box(c,HERO-5,y-5,4,2,0xffed7457);
        int step = altitude > 0 ? 1 : (int)distance/5 % 2;
        box(c,HERO+1-step,y-3,3,2+step,INK);
        box(c,HERO+7+step,y-3,3,3-step,INK);
    }

    private void box(Canvas c, int x, int y, int width, int height, int color) {
        paint.setColor(color);
        c.drawRect(x,y,x+width,y+height,paint);
    }
}
