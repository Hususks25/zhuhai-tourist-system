import hashlib
import secrets

def gen_hash(password: str):
    salt = secrets.token_hex(32)
    # 严格按照项目规则：salt在前，明文密码在后
    mix = (salt + password).encode("utf-8")
    pw_hash = hashlib.sha256(mix).hexdigest()
    return salt, pw_hash

# 全部账号统一密码：123456
accounts = [
    ("admin01","123456"),
    ("staff01","123456"),
    ("staff02","123456"),
    ("merchant01","123456"),
    ("merchant02","123456"),
    ("visitor01","123456"),
    ("visitor02","123456"),
    ("visitor03","123456"),
    ("visitor04","123456"),
    ("visitor05","123456"),
]

print("====复制下面全部SQL，粘贴到MySQL Workbench执行！====")
for username,pwd in accounts:
    salt,hx = gen_hash(pwd)
    print(f"UPDATE sys_user SET password_hash='{hx}',password_salt='{salt}' WHERE username='{username}';")
