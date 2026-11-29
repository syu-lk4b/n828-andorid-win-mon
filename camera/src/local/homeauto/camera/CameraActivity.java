package local.homeauto.camera;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.graphics.YuvImage;
import android.hardware.Camera;
import android.net.wifi.WifiManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.*;
import java.net.*;
import java.security.SecureRandom;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

@SuppressWarnings("deprecation")
public class CameraActivity extends Activity implements SurfaceHolder.Callback {
    private static final int PORT = 8766;
    private final Handler main = new Handler();
    private final ExecutorService encoder = Executors.newSingleThreadExecutor();
    private final AtomicBoolean encoding = new AtomicBoolean();
    private final Object frameLock = new Object();
    private volatile Camera camera;
    private volatile byte[] jpeg;
    private volatile long frameId, frameTime, startedAt;
    private volatile int width, height, rotation;
    private long lastEncode;
    private int cameraId;
    private boolean resumed, pausedByUser;
    private SurfaceView preview;
    private FrameLayout previewContainer;
    private TextView status;
    private Button toggle;
    private String key;
    private Server server;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        key = getPreferences(0).getString("access_key", null);
        if (key == null) {
            byte[] bytes = new byte[16]; new SecureRandom().nextBytes(bytes);
            StringBuilder hex = new StringBuilder();
            for (byte b : bytes) hex.append(String.format(Locale.US, "%02x", b & 255));
            key = hex.toString(); getPreferences(0).edit().putString("access_key", key).commit();
        }
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL); root.setBackgroundColor(Color.rgb(5, 10, 19));
        status = new TextView(this); status.setTextColor(Color.rgb(76, 245, 232));
        status.setTextSize(14); status.setPadding(14, 6, 14, 6); status.setGravity(Gravity.CENTER);
        root.addView(status, new LinearLayout.LayoutParams(-1, -2));
        previewContainer = new FrameLayout(this);
        preview = new SurfaceView(this); preview.getHolder().addCallback(this);
        previewContainer.addView(preview, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        previewContainer.addOnLayoutChangeListener(new View.OnLayoutChangeListener() {
            public void onLayoutChange(View v, int l, int t, int r, int b, int ol, int ot, int or, int ob) { fitPreview(); }
        });
        root.addView(previewContainer, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout controls = new LinearLayout(this);
        toggle = button("停止画面", controls, new View.OnClickListener() {
            public void onClick(View v) {
                pausedByUser = !pausedByUser;
                if (pausedByUser) stopCamera(); else startCamera();
            }
        });
        button("前 / 后镜头", controls, new View.OnClickListener() {
            public void onClick(View v) {
                int facing = Camera.CameraInfo.CAMERA_FACING_FRONT;
                Camera.CameraInfo current = new Camera.CameraInfo(); Camera.getCameraInfo(cameraId, current);
                if (current.facing == facing) facing = Camera.CameraInfo.CAMERA_FACING_BACK;
                for (int i = 0; i < Camera.getNumberOfCameras(); i++) {
                    Camera.CameraInfo info = new Camera.CameraInfo(); Camera.getCameraInfo(i, info);
                    if (info.facing == facing) { stopCamera(); cameraId = i; pausedByUser = false; startCamera(); break; }
                }
            }
        });
        button("复制观看地址", controls, new View.OnClickListener() {
            public void onClick(View v) {
                ((ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Camera", address()));
                status.setText("地址已复制 · " + address());
            }
        });
        root.addView(controls, new LinearLayout.LayoutParams(-1, -2)); setContentView(root);
        status.setText("CAM // DECK · 正在初始化相机");
    }

    private Button button(String label, LinearLayout parent, View.OnClickListener listener) {
        Button b = new Button(this); b.setText(label); b.setTextSize(13); b.setOnClickListener(listener);
        parent.addView(b, new LinearLayout.LayoutParams(0, -2, 1)); return b;
    }
    private String address() {
        int ip = ((WifiManager)getSystemService(Context.WIFI_SERVICE)).getConnectionInfo().getIpAddress();
        String host = (ip & 255) + "." + ((ip >> 8) & 255) + "." + ((ip >> 16) & 255) + "." + ((ip >> 24) & 255);
        return "http://" + host + ":" + PORT + "/?key=" + key;
    }
    @Override public void onResume() { super.onResume(); resumed = true; startCamera(); }
    @Override public void onPause() { resumed = false; stopCamera(); super.onPause(); }
    @Override public void onDestroy() { encoder.shutdownNow(); super.onDestroy(); }
    public void surfaceCreated(SurfaceHolder holder) { startCamera(); }
    public void surfaceChanged(SurfaceHolder holder, int format, int w, int h) { updateRotation(); }
    public void surfaceDestroyed(SurfaceHolder holder) { stopCamera(); }
    @Override public void onConfigurationChanged(Configuration config) { super.onConfigurationChanged(config); updateRotation(); }

    private void updateRotation() {
        Camera c = camera; if (c == null) return;
        Camera.CameraInfo info = new Camera.CameraInfo(); Camera.getCameraInfo(cameraId, info);
        int d = getWindowManager().getDefaultDisplay().getRotation();
        int degrees = d == Surface.ROTATION_90 ? 90 : d == Surface.ROTATION_180 ? 180 : d == Surface.ROTATION_270 ? 270 : 0;
        if (info.facing == Camera.CameraInfo.CAMERA_FACING_FRONT) {
            rotation = (info.orientation + degrees) % 360;
            c.setDisplayOrientation((360 - rotation) % 360);
        } else {
            rotation = (info.orientation - degrees + 360) % 360;
            c.setDisplayOrientation(rotation);
        }
        fitPreview();
    }
    private void fitPreview() {
        if (width == 0 || height == 0 || previewContainer.getHeight() == 0) return;
        int w = rotation % 180 == 0 ? width : height;
        int h = rotation % 180 == 0 ? height : width;
        double scale = Math.min(previewContainer.getWidth() / (double)w, previewContainer.getHeight() / (double)h);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams((int)(w * scale), (int)(h * scale), Gravity.CENTER);
        preview.setLayoutParams(p);
    }

    private void startCamera() {
        if (!resumed || pausedByUser || camera != null || !preview.getHolder().getSurface().isValid()) return;
        try {
            Camera c = Camera.open(cameraId); camera = c;
            Camera.Parameters p = c.getParameters();
            List<Camera.Size> sizes = p.getSupportedPreviewSizes();
            Camera.Size chosen = sizes.get(0); double best = Double.MAX_VALUE;
            for (Camera.Size s : sizes) {
                double score = Math.abs(s.width - 640) + Math.abs(s.height - 480);
                if (score < best) { chosen = s; best = score; }
            }
            width = chosen.width; height = chosen.height;
            p.setPreviewSize(width, height); p.setPreviewFormat(ImageFormat.NV21);
            List<String> focus = p.getSupportedFocusModes();
            if (focus != null && focus.contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO)) p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO);
            c.setParameters(p); updateRotation(); c.setPreviewDisplay(preview.getHolder());
            jpeg = null; frameId = 0; lastEncode = 0; startedAt = SystemClock.elapsedRealtime();
            final int bytes = width * height * 3 / 2;
            c.setPreviewCallbackWithBuffer(new Camera.PreviewCallback() {
                public void onPreviewFrame(final byte[] data, final Camera source) {
                    long now = SystemClock.elapsedRealtime();
                    if (data == null || source != camera) return;
                    if (now - lastEncode < 200 || !encoding.compareAndSet(false, true)) {
                        source.addCallbackBuffer(data); return;
                    }
                    lastEncode = now;
                    final int w = width, h = height;
                    encoder.execute(new Runnable() { public void run() {
                        try {
                            ByteArrayOutputStream out = new ByteArrayOutputStream(64 * 1024);
                            if (new YuvImage(data, ImageFormat.NV21, w, h, null).compressToJpeg(new Rect(0, 0, w, h), 55, out) && source == camera) {
                                synchronized (frameLock) {
                                    jpeg = out.toByteArray(); frameId++; frameTime = SystemClock.elapsedRealtime(); frameLock.notifyAll();
                                }
                            }
                        } catch (RuntimeException ignored) {
                        } finally {
                            encoding.set(false);
                            main.post(new Runnable() { public void run() {
                                if (source == camera) try { source.addCallbackBuffer(data); } catch (RuntimeException ignored) { }
                            }});
                        }
                    }});
                }
            });
            for (int i = 0; i < 3; i++) c.addCallbackBuffer(new byte[bytes]);
            c.startPreview(); server = new Server(); server.start();
            toggle.setText("停止画面");
            status.setText("LIVE · " + width + " × " + height + " · 最高 5 FPS · 不录音 / 不录像\n" + address());
        } catch (Exception e) {
            stopCamera(); status.setText("相机启动失败：" + e.getClass().getSimpleName() + " " + e.getMessage());
        }
    }

    private void stopCamera() {
        Server s = server; server = null; if (s != null) s.close();
        Camera c = camera; camera = null;
        if (c != null) {
            try { c.setPreviewCallbackWithBuffer(null); c.stopPreview(); } catch (RuntimeException ignored) { }
            c.release();
        }
        synchronized (frameLock) { jpeg = null; frameLock.notifyAll(); }
        if (toggle != null) toggle.setText("开始画面");
        if (status != null) status.setText("画面已停止 · 返回此应用后可继续");
    }

    private class Server {
        private final ServerSocket listener;
        private final Set<Socket> clients = Collections.synchronizedSet(new HashSet<Socket>());
        private final ExecutorService workers = new ThreadPoolExecutor(0, 6, 10, TimeUnit.SECONDS, new SynchronousQueue<Runnable>());
        private final Semaphore streams = new Semaphore(2);
        private volatile boolean running = true;
        Server() throws IOException {
            listener = new ServerSocket(); listener.setReuseAddress(true);
            listener.bind(new InetSocketAddress(PORT), 8);
        }
        void start() {
            new Thread(new Runnable() { public void run() {
                while (running) {
                    Socket incoming = null;
                    try {
                        incoming = listener.accept(); incoming.setSoTimeout(4000);
                        final Socket client = incoming; clients.add(client);
                        workers.execute(new Runnable() { public void run() {
                            try { serve(client); } catch (Exception ignored) { }
                            finally { clients.remove(client); try { client.close(); } catch (IOException ignored) { } }
                        }});
                    } catch (IOException e) { if (!running) break; }
                    catch (RejectedExecutionException e) {
                        if (incoming != null) { clients.remove(incoming); try { incoming.close(); } catch (IOException ignored) { } }
                    }
                }
            }}, "camera-http").start();
        }
        void close() {
            running = false; try { listener.close(); } catch (IOException ignored) { }
            synchronized (clients) { for (Socket s : clients) try { s.close(); } catch (IOException ignored) { } }
            workers.shutdownNow(); synchronized (frameLock) { frameLock.notifyAll(); }
        }
        private String line(InputStream in) throws IOException {
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            for (int i = 0; i < 4096; i++) {
                int b = in.read(); if (b < 0) throw new EOFException();
                if (b == 10) return buf.toString("US-ASCII").trim();
                buf.write(b);
            }
            throw new IOException("Request too long");
        }
        private void reply(OutputStream out, int code, String type, byte[] body) throws IOException {
            String header = "HTTP/1.1 " + code + " " + (code == 200 ? "OK" : "Unavailable") + "\r\nContent-Type: " + type
                + "\r\nContent-Length: " + body.length + "\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nConnection: close\r\n\r\n";
            out.write(header.getBytes("US-ASCII")); out.write(body); out.flush();
        }
        private void serve(Socket socket) throws Exception {
            InputStream in = socket.getInputStream(); OutputStream out = socket.getOutputStream();
            String[] req = line(in).split(" ");
            for (int i = 0; i < 50; i++) { if (line(in).length() == 0) break; if (i == 49) return; }
            if (req.length < 2 || !"GET".equals(req[0])) { reply(out, 405, "text/plain", "GET only".getBytes("UTF-8")); return; }
            URI uri = new URI(req[1]); String supplied = "";
            if (uri.getRawQuery() != null) for (String part : uri.getRawQuery().split("&")) {
                if (part.startsWith("key=")) supplied = part.substring(4);
            }
            if (!key.equals(supplied)) { reply(out, 403, "text/plain; charset=utf-8", "需要完整的观看地址".getBytes("UTF-8")); return; }
            String path = uri.getPath();
            if ("/".equals(path)) {
                InputStream asset = getAssets().open("viewer.html"); ByteArrayOutputStream html = new ByteArrayOutputStream();
                try { byte[] b = new byte[8192]; int n; while ((n = asset.read(b)) != -1) html.write(b, 0, n); } finally { asset.close(); }
                reply(out, 200, "text/html; charset=utf-8", html.toByteArray());
            } else if ("/status".equals(path)) {
                long age = frameTime == 0 ? -1 : SystemClock.elapsedRealtime() - frameTime;
                double fps = frameId * 1000.0 / Math.max(1, SystemClock.elapsedRealtime() - startedAt);
                Camera.CameraInfo info = new Camera.CameraInfo(); Camera.getCameraInfo(cameraId, info);
                String json = String.format(Locale.US, "{\"width\":%d,\"height\":%d,\"rotation\":%d,\"frames\":%d,\"fps\":%.1f,\"age_ms\":%d,\"camera\":\"%s\"}", width, height, rotation, frameId, fps, age, info.facing == 1 ? "front" : "back");
                reply(out, 200, "application/json", json.getBytes("UTF-8"));
            } else if ("/snapshot.jpg".equals(path)) {
                byte[] frame = jpeg;
                reply(out, frame == null ? 503 : 200, frame == null ? "text/plain" : "image/jpeg", frame == null ? "Waiting for camera".getBytes("UTF-8") : frame);
            } else if ("/stream.mjpg".equals(path)) {
                if (!streams.tryAcquire()) { reply(out, 503, "text/plain", "Two viewers maximum".getBytes("UTF-8")); return; }
                try {
                    out.write("HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=frame\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n".getBytes("US-ASCII")); out.flush();
                    long sent = -1;
                    while (running) {
                        byte[] frame;
                        synchronized (frameLock) {
                            while (running && (jpeg == null || sent == frameId)) frameLock.wait(2000);
                            if (!running) break;
                            frame = jpeg; sent = frameId;
                        }
                        if (frame == null) continue;
                        out.write(("--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + frame.length + "\r\n\r\n").getBytes("US-ASCII"));
                        out.write(frame); out.write("\r\n".getBytes("US-ASCII")); out.flush();
                    }
                } finally { streams.release(); }
            } else reply(out, 404, "text/plain", "Not found".getBytes("UTF-8"));
        }
    }
}
