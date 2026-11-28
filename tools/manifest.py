#!/usr/bin/env python3
"""Write a BUILD-MANIFEST JSON for a ZRT image and its inputs."""
import hashlib, json, os, subprocess, sys, time

def h(p):
    b=open(p,'rb').read()
    return {"file": os.path.abspath(p), "size": len(b),
            "md5": hashlib.md5(b).hexdigest(), "sha256": hashlib.sha256(b).hexdigest()}

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: manifest.py OUT.json IMAGE [INPUT ...]")
    out, files = sys.argv[1], sys.argv[2:]
    man = {
        "schema": "thingino-zrt/build-manifest/1",
        "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_rev": subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True).stdout.strip(),
        "image": h(files[0]),
        "inputs": [h(f) for f in files[1:] if os.path.isfile(f)],
    }
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    json.dump(man, open(out,"w"), indent=2)
    print("wrote", out)

if __name__ == "__main__":
    main()
