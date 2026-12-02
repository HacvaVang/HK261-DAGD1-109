"""RESTler token_refresh_cmd cho crAPI, 2 user (namespace checker cần >= 2 user)."""
import json, sys, urllib.request

host = sys.argv[1] if len(sys.argv) > 1 else "http://crapi-web"


def login(email):
    req = urllib.request.Request(f"{host}/identity/api/auth/login",
                                 data=json.dumps({"email": email, "password": "Restler#2026"}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["token"]


print("{u'user1':{}, u'user2':{}}")
print(f"Authorization: Bearer {login('restler1@example.com')}")
print("---")
print(f"Authorization: Bearer {login('restler2@example.com')}")
