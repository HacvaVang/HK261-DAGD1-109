import json, sys, urllib.request
host = sys.argv[1] if len(sys.argv) > 1 else "http://crapi-web"
def login(email):
    req = urllib.request.Request(f"{host}/identity/api/auth/login",
        data=json.dumps({"email": email, "password": "RtTest#2026"}).encode(),
        headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["token"]
print("{u'user1':{}, u'user2':{}}")
print(f"Authorization: Bearer {login('rt_a@example.com')}")
print("---")
print(f"Authorization: Bearer {login('rt_b@example.com')}")
