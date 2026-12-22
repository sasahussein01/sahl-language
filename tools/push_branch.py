import base64, json, os, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response
ROOT=os.path.expanduser("~/workspace/new-language")
REPO="/repos/sasahussein01/sahl-language"; BRANCH="sahl-1.0"
def api(method,path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request("https://api.github.com"+path,data=data,method=method)
    req.add_header("Accept","application/vnd.github+json")
    if data: req.add_header("Content-Type","application/json")
    add_surrogate_to_request(req,"custom.github",allowed_hosts=["api.github.com"])
    try:
        with urllib.request.urlopen(req,timeout=120) as r: return read_json_response(r)
    except urllib.error.HTTPError as e:
        print(method,path,e.code,e.read().decode(errors="replace")[:500]); raise SystemExit(1)
msg=sys.argv[1]; paths=sys.argv[2:]
ref=api("GET",f"{REPO}/git/refs/heads/{BRANCH}"); parent=ref["object"]["sha"]
commit=api("GET",f"{REPO}/git/commits/{parent}"); base_tree=commit["tree"]["sha"]
tree=[]
def add(fp):
    rp=os.path.relpath(fp,ROOT)
    b=api("POST",REPO+"/git/blobs",{"content":base64.b64encode(open(fp,"rb").read()).decode(),"encoding":"base64"})
    tree.append({"path":rp,"mode":"100644","type":"blob","sha":b["sha"]})
for rel in paths:
    full=os.path.join(ROOT,rel)
    if not os.path.exists(full):
        tree.append({"path":rel,"mode":"100644","type":"blob","sha":None}); continue
    if os.path.isdir(full):
        for dp,dn,fn in os.walk(full):
            dn[:]=[d for d in dn if d not in ("build","__pycache__",".sahl-cache")]
            for f in fn:
                if not f.endswith(".idsig"): add(os.path.join(dp,f))
    else: add(full)
t=api("POST",REPO+"/git/trees",{"base_tree":base_tree,"tree":tree})
c=api("POST",REPO+"/git/commits",{"message":msg,"tree":t["sha"],"parents":[parent]})
api("PATCH",f"{REPO}/git/refs/heads/{BRANCH}",{"sha":c["sha"]})
print("branch commit",c["sha"][:7],msg,"files",len(tree))
