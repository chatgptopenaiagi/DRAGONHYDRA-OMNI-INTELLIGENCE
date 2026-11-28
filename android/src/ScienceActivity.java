package io.github.chatgptopenaiagi.omnicommunity;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

public final class ScienceActivity extends Activity {
    private WebView web;
    private String pending;
    private android.webkit.ValueCallback<Uri[]> picker;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web=new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setAllowUniversalAccessFromFileURLs(false);
        web.getSettings().setBlockNetworkLoads(true);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
        });
        web.setWebChromeClient(new android.webkit.WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView view,android.webkit.ValueCallback<Uri[]> callback,FileChooserParams params){
                if(picker!=null)picker.onReceiveValue(null);
                picker=callback;
                Intent choose=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                startActivityForResult(choose,2);
                return true;
            }
        });
        web.addJavascriptInterface(new Export(),"ScienceExport");
        setContentView(web);
        web.loadUrl("file:///android_asset/playground/"+(getIntent().getBooleanExtra("knowledge",false)?"knowledge.html":"science.html"));
    }
    public final class Export {
        @JavascriptInterface public void save(String report){
            saveAs(report,"json");
        }
        @JavascriptInterface public void saveAs(String report,String ext){
            if(!("json".equals(ext)||"md".equals(ext)||"html".equals(ext)))return;
            runOnUiThread(()->{
                if(pending!=null)return;
                pending=report;
                Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("md".equals(ext)?"text/markdown":"html".equals(ext)?"text/html":"application/json");
                i.putExtra(Intent.EXTRA_TITLE,"strategy-report."+ext);
                startActivityForResult(i,1);
            });
        }
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==2 && picker!=null){
            picker.onReceiveValue(result==RESULT_OK && data!=null && data.getData()!=null?new Uri[]{data.getData()}:null);
            picker=null;
            return;
        }
        if(request==1 && result==RESULT_OK && data!=null && pending!=null){
            try(OutputStream out=getContentResolver().openOutputStream(data.getData())){
                out.write(pending.getBytes(StandardCharsets.UTF_8));
            }catch(Exception e){android.widget.Toast.makeText(this,"Export failed",android.widget.Toast.LENGTH_LONG).show();}
        }
        pending=null;
    }
    @Override protected void onDestroy(){
        web.removeJavascriptInterface("ScienceExport");
        web.destroy();
        super.onDestroy();
    }
}

