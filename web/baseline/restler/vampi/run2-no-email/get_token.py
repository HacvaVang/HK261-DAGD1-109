"""RESTler token_refresh_cmd: in ra token theo định dạng RESTler yêu cầu."""
import json, sys, urllib.request

host = sys.argv[1] if len(sys.argv) > 1 else "http://vampi:5000"
req = urllib.request.Request(f"{host}/users/v1/login",
                             data=json.dumps({"username": "name1", "password": "pass1"}).encode(),
                             headers={"Content-Type": "application/json"})
token = json.load(urllib.request.urlopen(req))["auth_token"]
print("{u'user1':{}}")
print(f"Authorization: Bearer {token}")
