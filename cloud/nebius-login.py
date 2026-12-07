#!/usr/bin/env python3
"""nebius-login.py: sign the Nebius CLI in as a user without its 10-minute loopback listener.
  start          make a PKCE pair (kept in ~/.nebius/pending-login.json, mode 600) and print the sign-in link; it stays good until it is used
  finish <url>   take the address the browser was sent to after sign-in (http://127.0.0.1:53682/?code=…&state=…), exchange the code for a token
                 at auth.nebius.com, and put the token where the CLI keeps it (~/.nebius/credentials.yaml, the active profile's federation cache)
Same public client and steps as the CLI itself (nebius-cli, /oauth2/authorize + /oauth2/token, PKCE S256); no secret is involved but the one-time code."""
import base64, hashlib, json, os, secrets, sys, time, urllib.parse, urllib.request
HOME = os.path.expanduser("~/.nebius"); PENDING = f"{HOME}/pending-login.json"; AUTH = "https://auth.nebius.com"; CLIENT = "nebius-cli"; REDIRECT = "http://127.0.0.1:53682"
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def start():
    verifier = b64(secrets.token_bytes(48)); state = b64(secrets.token_bytes(16))
    fd = os.open(PENDING, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump({"verifier": verifier, "state": state, "made": int(time.time())}, f)
    q = {"client_id": CLIENT, "response_type": "code", "scope": "openid", "redirect_uri": REDIRECT, "state": state,
         "code_challenge": b64(hashlib.sha256(verifier.encode()).digest()), "code_challenge_method": "S256"}
    print(f"{AUTH}/oauth2/authorize?{urllib.parse.urlencode(q)}")

def profile():
    for line in open(f"{HOME}/config.yaml"):
        if line.startswith("default:"): return line.split(":", 1)[1].strip()
    sys.exit("no default profile in ~/.nebius/config.yaml")

def finish(url):
    p = json.load(open(PENDING)); q = urllib.parse.parse_qs(urllib.parse.urlparse(url.strip()).query)
    if q.get("state", [""])[0] != p["state"]: sys.exit("this address is from another sign-in link (state does not match)")
    if "error" in q: sys.exit(f"sign-in refused: {q['error'][0]} {q.get('error_description', [''])[0]}")
    body = urllib.parse.urlencode({"grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": REDIRECT, "client_id": CLIENT, "code_verifier": p["verifier"]}).encode()
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"{AUTH}/oauth2/token", body, {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json", "User-Agent": "nebius-cli/0.12.312"}), timeout=30))
    except urllib.error.HTTPError as e: sys.exit(f"token exchange failed: HTTP {e.code} {e.read()[:300]!r}")
    tok = r.get("access_token") or sys.exit(f"no access_token in the answer (keys: {sorted(r)})")
    exp = int(time.time()) + int(r.get("expires_in", 43200))
    key = f"federation/auth.nebius.com//{profile()}"
    fd = os.open(f"{HOME}/credentials.yaml", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: f.write(f"tokens:\n    {key}:\n        token: {tok}\n        expires_at: {exp}\n")
    os.remove(PENDING); print(f"signed in; token for {key} until {time.strftime('%Y-%m-%d %H:%M', time.localtime(exp))}")

{"start": lambda: start(), "finish": lambda: finish(sys.argv[2])}[sys.argv[1]]()
