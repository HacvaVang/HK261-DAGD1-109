"""RESTler token_refresh_cmd cho 2 user (namespace checker cần >= 2 user)."""
import json, sys, urllib.request

host = sys.argv[1] if len(sys.argv) > 1 else "http://vampi:5000"


def login(u, p):
    req = urllib.request.Request(f"{host}/users/v1/login", data=json.dumps({"username": u, "password": p}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["auth_token"]


print("{u'user1':{}, u'user2':{}}")
print(f"Authorization: Bearer {login('name1', 'pass1')}")
print("---")
print(f"Authorization: Bearer {login('name2', 'pass2')}")
