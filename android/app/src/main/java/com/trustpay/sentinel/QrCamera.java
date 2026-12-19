package com.trustpay.sentinel;

import android.app.Activity;
import android.content.Intent;
import android.hardware.Camera;
import android.os.*;
import android.view.*;
import android.widget.*;
import com.google.zxing.PlanarYUVLuminanceSource;

/** Open, decode and release on one looper. Never enqueue a second preview frame. */
@SuppressWarnings("deprecation")
public final class QrCamera extends Activity implements SurfaceHolder.Callback {
    private final HandlerThread thread=new HandlerThread("qr-preview");
    private Handler worker;
    private volatile boolean closing;
    private Camera camera;

    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        thread.start();
        worker=new Handler(thread.getLooper());
        LinearLayout layout=new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        SurfaceView preview=new SurfaceView(this);
        layout.addView(preview,new LinearLayout.LayoutParams(-1,0,1));
        Button cancel=new Button(this);
        cancel.setText("Aim at one QR • Cancel");
        cancel.setOnClickListener(v->finish());
        layout.addView(cancel);
        setContentView(layout);
        preview.getHolder().addCallback(this);
    }

    @Override public void surfaceCreated(SurfaceHolder holder){
        worker.post(()->{
            if(closing)return;
            try{
                camera=Camera.open();
                if(closing || !holder.getSurface().isValid()){release();return;}
                camera.setDisplayOrientation(90);
                Camera.Parameters p=camera.getParameters();
                Camera.Size selected=null;
                for(Camera.Size size:p.getSupportedPreviewSizes()){
                    if(size.width<=1280 && size.height<=960 &&
                        (selected==null||size.width*size.height>selected.width*selected.height))selected=size;
                }
                if(selected!=null)p.setPreviewSize(selected.width,selected.height);
                if(p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))
                    p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
                camera.setParameters(p);
                camera.setErrorCallback((error,device)->runOnUiThread(this::finish));
                camera.setPreviewDisplay(holder);
                camera.startPreview();
                capture(camera.getParameters().getPreviewSize());
            }catch(Exception e){release();runOnUiThread(this::finish);}
        });
    }

    private void capture(Camera.Size size){
        if(camera==null||closing)return;
        try{
            camera.setOneShotPreviewCallback((bytes,device)->{
                if(device!=camera||closing)return;
                try{
                    String raw=LocalExtraction.qr(new PlanarYUVLuminanceSource(bytes,size.width,size.height,
                        0,0,size.width,size.height,false));
                    runOnUiThread(()->{
                        if(closing||isFinishing())return;
                        setResult(RESULT_OK,new Intent().putExtra("qr",raw));
                        finish();
                    });
                }catch(Exception unreadable){
                    if(!closing)worker.postDelayed(()->capture(size),120);
                }
            });
        }catch(RuntimeException disconnected){runOnUiThread(this::finish);}
    }

    private void release(){
        if(camera!=null){camera.release();camera=null;}
    }
    private void closeCamera(){
        if(!closing){
            closing=true;
            worker.post(this::release);
            thread.quitSafely();
        }
    }
    @Override public void surfaceChanged(SurfaceHolder holder,int format,int width,int height){}
    @Override public void surfaceDestroyed(SurfaceHolder holder){closeCamera();}
    @Override protected void onPause(){closeCamera();super.onPause();finish();}
    @Override protected void onDestroy(){closeCamera();super.onDestroy();}
}
