package com.trustpay.sentinel;

import android.content.Context;
import android.graphics.*;
import android.graphics.pdf.PdfRenderer;
import android.media.ExifInterface;
import android.os.ParcelFileDescriptor;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.*;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.multi.qrcode.QRCodeMultiReader;
import java.util.concurrent.TimeUnit;
import java.io.*;
import java.util.*;

final class LocalExtraction {
    static final int LIMIT=10*1024*1024;
    final List<Rect> boxes=new ArrayList<>();
    String warning="";
    boolean pdf;

    static String qr(LuminanceSource source) throws Exception {
        Result[] results=new QRCodeMultiReader().decodeMultiple(new BinaryBitmap(new HybridBinarizer(source)),
            Collections.singletonMap(DecodeHintType.TRY_HARDER,Boolean.TRUE));
        if(results.length!=1)throw new IOException("Select one QR");
        return results[0].getText();
    }

    static byte[] bounded(InputStream in) throws IOException {
        ByteArrayOutputStream buffer=new ByteArrayOutputStream();
        byte[] chunk=new byte[16384];
        for(int n;(n=in.read(chunk))!=-1;){
            if(Thread.currentThread().isInterrupted()||buffer.size()+n>LIMIT)throw new IOException();
            buffer.write(chunk,0,n);
        }
        return buffer.toByteArray();
    }

    String read(Context app,InputStream in,boolean scan) throws Exception {
        byte[] bytes=bounded(in);
        if(!scan && bytes.length>=5 && new String(bytes,0,5,"US-ASCII").equals("%PDF-")){
            pdf=true;
            return pages(app,bytes);
        }
        BitmapFactory.Options options=new BitmapFactory.Options();
        options.inJustDecodeBounds=true;
        BitmapFactory.decodeByteArray(bytes,0,bytes.length,options);
        if(options.outWidth<1||options.outHeight<1||options.outWidth>12000||options.outHeight>12000
            ||(long)options.outWidth*options.outHeight>40000000L
            ||!("image/jpeg".equals(options.outMimeType)||"image/png".equals(options.outMimeType)))throw new IOException();
        options.inJustDecodeBounds=false;
        options.inSampleSize=1;
        while(Math.max(options.outWidth,options.outHeight)/options.inSampleSize>2048)options.inSampleSize*=2;
        Bitmap b=BitmapFactory.decodeByteArray(bytes,0,bytes.length,options);
        if(b==null)throw new IOException();
        try {
            if("image/jpeg".equals(options.outMimeType)){
                int orientation=new ExifInterface(new ByteArrayInputStream(bytes)).getAttributeInt(ExifInterface.TAG_ORIENTATION,1);
                Matrix matrix=new Matrix();
                matrix.setRotate(orientation==3||orientation==4?180:orientation==5||orientation==6?90:orientation==7||orientation==8?270:0);
                if(orientation==2||orientation==4||orientation==5||orientation==7)matrix.postScale(-1,1);
                Bitmap oriented=Bitmap.createBitmap(b,0,0,b.getWidth(),b.getHeight(),matrix,true);
                if(oriented!=b)b.recycle();
                b=oriented;
            }
            if(scan){
                int w=b.getWidth(),h=b.getHeight();
                int[] pixels=new int[w*h];
                b.getPixels(pixels,0,w,0,0,w,h);
                return qr(new RGBLuminanceSource(w,h,pixels));
            }
            return ocr(b);
        } finally {b.recycle();}
    }

    private String ocr(Bitmap image) throws Exception {
        try(TextRecognizer client=TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)){
            Text text=Tasks.await(client.process(InputImage.fromBitmap(image,0)),15,TimeUnit.SECONDS);
            for(Text.TextBlock block:text.getTextBlocks()){
                if(block.getBoundingBox()!=null && boxes.size()<128)boxes.add(block.getBoundingBox());
            }
            return text.getText();
        }
    }

    private String pages(Context app,byte[] bytes) throws Exception {
        File file=File.createTempFile("review-", ".pdf",app.getCacheDir());
        try {
            try(FileOutputStream out=new FileOutputStream(file)){out.write(bytes);}
            try(ParcelFileDescriptor fd=ParcelFileDescriptor.open(file,ParcelFileDescriptor.MODE_READ_ONLY);
                PdfRenderer renderer=new PdfRenderer(fd)){
                // Drop the directory entry as soon as the renderer owns the file descriptor.
                if(!file.delete())throw new IOException();
                int count=renderer.getPageCount();
                if(count>5)warning="Only the first five pages were read. ";
                StringBuilder text=new StringBuilder();
                for(int i=0;i<Math.min(count,5);i++){
                    if(Thread.interrupted())throw new InterruptedException();
                    try(PdfRenderer.Page page=renderer.openPage(i)){
                        int w=page.getWidth(),h=page.getHeight();
                        if(w<1||h<1||w>20000||h>20000)throw new IOException();
                        float scale=1800f/Math.max(w,h);
                        Bitmap b=Bitmap.createBitmap(Math.max(1,Math.round(w*scale)),Math.max(1,Math.round(h*scale)),Bitmap.Config.ARGB_8888);
                        try{
                            b.eraseColor(Color.WHITE);
                            page.render(b,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
                            text.append(ocr(b)).append('\n');
                        } finally {b.recycle();}
                    }
                }
                return text.toString().trim();
            }
        } finally {if(file.exists())file.delete();}
    }
}
