import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.project import _merge_library_manifests

NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'
def manifest(meta):
    return f'''<manifest {NS} package="androidx.startup"><application>
    <provider android:name="androidx.startup.InitializationProvider"
      android:authorities="${{applicationId}}.androidx-startup" android:exported="false">
      <meta-data android:name="{meta}" android:value="androidx.startup"/>
    </provider></application></manifest>'''

def main():
    with tempfile.TemporaryDirectory() as d:
        paths=[]
        for i,meta in enumerate(["androidx.emoji2.text.EmojiCompatInitializer",
                                 "androidx.lifecycle.ProcessLifecycleInitializer"]):
            p=os.path.join(d,f"m{i}.xml"); open(p,"w").write(manifest(meta))
            paths.append((p,"androidx.startup"))
        perms, top, children, warns = _merge_library_manifests(paths,"com.example.app",[])
        assert children.count("InitializationProvider")==1, children
        assert "EmojiCompatInitializer" in children
        assert "ProcessLifecycleInitializer" in children, children
        assert "com.example.app.androidx-startup" in children
    print("test_wave13_manifest: 1 passed")

if __name__=="__main__":
    main()
