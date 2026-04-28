# decrypt_aes_guess.py
# 需要: pip install pycryptodome cryptography
import os
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2, scrypt
from Crypto.Util.Padding import unpad
from hashlib import sha256
from binascii import hexlify

INFILE = "encrypted.bin"        # 输入被加密文件路径（把你的文件复制到脚本同目录并改名）
OUTPREFIX = "try_decrypt_"      # 输出前缀，脚本会输出多个尝试文件
PASSWORDS = ["your_password_here", "可能的密码1", "可能的密码2"]  # 把你可能的密码都放这里（可以很多）

# 参数
PBKDF2_ITERS = 100000
SCRYPT_PARAMS = {"N": 2**14, "r":8, "p":1}

def looks_like_zip(data):
    return data[:4] == b'PK\x03\x04'

def try_openssl_salted(data, password):
    # OpenSSL "Salted__" header: b"Salted__" + 8 bytes salt, then ciphertext
    if not data.startswith(b"Salted__"):
        return None
    salt = data[8:16]
    ct = data[16:]
    # EVP_BytesToKey equivalent (MD5 based) - reproduce OpenSSL legacy derivation
    from hashlib import md5
    key_iv = b""
    prev = b""
    while len(key_iv) < 32+16:
        prev = md5(prev + password.encode('utf-8') + salt).digest()
        key_iv += prev
    key = key_iv[:32]
    iv = key_iv[32:48]
    try:
        dec = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
        dec = unpad(dec, AES.block_size)
        return dec
    except Exception as e:
        return None

def try_iv_prefixed(data, password, mode="CBC", kdf="pbkdf2"):
    # Try pattern: [IV][ciphertext], IV len 12 or 16; modes: GCM (12), CBC(16), CTR(16)
    for iv_len in (12, 16):
        if len(data) <= iv_len:
            continue
        iv = data[:iv_len]
        ct = data[iv_len:]
        # Try derive key
        key = derive_key(password, kdf)
        # GCM case: assume 16-byte tag at end
        if iv_len == 12:
            # try GCM (tag last 16 bytes)
            if len(ct) > 16:
                tag = ct[-16:]
                ciphertext = ct[:-16]
                try:
                    from Crypto.Cipher import AES as AESmod
                    cipher = AESmod.new(key, AESmod.MODE_GCM, nonce=iv)
                    dec = cipher.decrypt_and_verify(ciphertext, tag)
                    return dec
                except Exception:
                    pass
        # Try CBC
        try:
            dec = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
            dec = unpad(dec, AES.block_size)
            return dec
        except Exception:
            pass
        # Try CTR
        try:
            from Crypto.Util import Counter
            ctr = Counter.new(128, initial_value=int.from_bytes(iv.ljust(16,b'\x00'), 'big'))
            dec = AES.new(key, AES.MODE_CTR, counter=ctr).decrypt(ct)
            return dec
        except Exception:
            pass
    return None

def derive_key(password, kdf="pbkdf2", salt=None):
    if salt is None:
        # if no salt provided, use empty salt (some implementations do)
        salt = b""
    if kdf == "pbkdf2":
        return PBKDF2(password.encode('utf-8'), salt, dkLen=32, count=PBKDF2_ITERS, hmac_hash_module=sha256)
    elif kdf == "scrypt":
        return scrypt(password.encode('utf-8'), salt, 32, **SCRYPT_PARAMS)
    else:
        # direct sha256(password) fallback
        return sha256(password.encode('utf-8')).digest()

def try_raw_key(password, data):
    # interpret password as hex key or passphrase->sha256
    # if password looks like 64-hex, use as key
    try:
        if all(c in "0123456789abcdefABCDEF" for c in password) and len(password) in (64, 64):
            key = bytes.fromhex(password)
        else:
            key = sha256(password.encode('utf-8')).digest()
    except Exception:
        key = sha256(password.encode('utf-8')).digest()
    # Try ECB first (not likely), then try prefixed IV attempts with key.
    try:
        dec = AES.new(key, AES.MODE_ECB).decrypt(data)
        try:
            dec2 = unpad(dec, AES.block_size)
            return dec2
        except Exception:
            return dec
    except Exception:
        return None

def main():
    with open(INFILE, "rb") as f:
        data = f.read()
    for pwd in PASSWORDS:
        print("尝试密码:", pwd)
        # 1) OpenSSL salted
        out = try_openssl_salted(data, pwd)
        if out:
            print("OpenSSL Salted__ 成功！写出文件")
            fname = OUTPREFIX + "openssl_" + safe_name(pwd) + ".bin"
            open(fname, "wb").write(out)
            if looks_like_zip(out):
                print("看起来像 ZIP/xlsx ->", fname)
            continue
        # 2) IV-prefixed tries with pbkdf2 & scrypt
        for kdf in ("pbkdf2", "scrypt"):
            out = try_iv_prefixed(data, pwd, kdf=kdf)
            if out:
                print(f"成功 (iv-prefixed, kdf={kdf}) -> 写出")
                fname = OUTPREFIX + f"ivpref_{kdf}_" + safe_name(pwd) + ".bin"
                open(fname, "wb").write(out)
                if looks_like_zip(out):
                    print("看起来像 ZIP/xlsx ->", fname)
                break
        if out:
            continue
        # 3) try raw key heuristics
        out = try_raw_key(pwd, data)
        if out:
            print("尝试 raw key/sha256(password) 得到输出 -> 写出")
            fname = OUTPREFIX + "rawkey_" + safe_name(pwd) + ".bin"
            open(fname, "wb").write(out)
            if looks_like_zip(out):
                print("看起来像 ZIP/xlsx ->", fname)
            continue
        print("密码", pwd, "尝试失败\n")

def safe_name(s):
    return "".join(c for c in s if c.isalnum())[:20]

if __name__ == "__main__":
    main()
