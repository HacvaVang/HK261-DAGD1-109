"""RESTler token_refresh_cmd cho RESTaurant: 2 tài khoản Customer (NameSpaceRule cần >= 2 user).
Lab dùng DB trong RAM nên tài khoản mất khi container khởi động lại: đăng ký trước (bỏ qua nếu đã có), rồi lấy token."""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

host = sys.argv[1] if len(sys.argv) > 1 else "http://restaurant:8091"
PASSWORD = "RtRest#2026"
USERS = [("rt_rest_a", "0900000401"), ("rt_rest_b", "0900000402")]


def register(username, phone):
    body = json.dumps({"username": username, "password": PASSWORD, "phone_number": phone,
                       "first_name": "rt", "last_name": username}).encode()
    req = urllib.request.Request(f"{host}/register", data=body, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        if e.code != 403:          # 403 = đã tồn tại
            raise


def token(username):
    form = urllib.parse.urlencode({"username": username, "password": PASSWORD}).encode()
    req = urllib.request.Request(f"{host}/token", data=form,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    return json.load(urllib.request.urlopen(req))["access_token"]


for u, phone in USERS:
    register(u, phone)
print("{u'user1':{}, u'user2':{}}")
print(f"Authorization: Bearer {token(USERS[0][0])}")
print("---")
print(f"Authorization: Bearer {token(USERS[1][0])}")
