"""Time-based one-time passwords (RFC 6238) as used by authenticator apps: SHA-1, 6 digits, 30 seconds."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote
import segno

STEP = 30
DIGITS = 6

def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()

def code_at(secret:str, step:int) -> str:
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10 ** DIGITS).zfill(DIGITS)

def verify(secret:str, code:str, last_step) -> int:
    """Returns the step the code belongs to, or None. One step before and after counts too, against
    clocks that are a bit off. A code at or before last_step was already used and is refused."""
    code = "".join(code.split())
    now = int(time.time()) // STEP
    for step in (now - 1, now, now + 1):
        if (last_step is None or step > last_step) and hmac.compare_digest(code_at(secret, step), code):
            return step
    return None

def uri(secret:str, email:str) -> str:
    return f"otpauth://totp/BiggerView:{quote(email)}?secret={secret}&issuer=BiggerView"

def qr_svg(text:str) -> str:
    return segno.make(text, error='m').svg_inline(border=2, omitsize=True, dark='#000', light='#fff')
