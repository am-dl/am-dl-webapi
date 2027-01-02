import secrets
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

from am_dl_web.core.errors import ServiceError
from am_dl_web.drm.widevine import messages as wv


def request_id():
    return (''.join(secrets.choice('ABCDEF0123456789') for _ in range(16)) + '01' + '0' * 14).encode('ascii')


def key_id(raw):
    if len(raw) == 16:
        return raw
    marker = raw.find(b'pssh')
    if marker >= 4:
        pos = marker + 4
        version, pos = raw[pos], pos + 4 + 16
        if version >= 1 and pos + 4 <= len(raw):
            pos += 4 + 16 * int.from_bytes(raw[pos:pos + 4], 'big')
        if pos + 4 <= len(raw):
            size = int.from_bytes(raw[pos:pos + 4], 'big')
            try:
                header = wv.CencHeader.FromString(raw[pos + 4:pos + 4 + size])
            except Exception:
                header = None
            if header is not None and len(header.key_id) and len(header.key_id[0]) == 16:
                return header.key_id[0]
    raise ServiceError('unexpected widevine key material')


def build(device, kid):
    signed = wv.SignedLicenseRequest(Type=wv.LICENSE_REQUEST)
    message = signed.Msg
    message.ClientId.ParseFromString(device.client_id)
    cenc = message.ContentId.CencId
    cenc.Pssh.algorithm = wv.AES_CTR
    cenc.Pssh.key_id.append(kid)
    cenc.Pssh.provider, cenc.Pssh.content_id, cenc.Pssh.policy = '', b'', ''
    cenc.LicenseType, cenc.RequestId = wv.DEFAULT_LICENSE, request_id()
    message.Type, message.RequestTime = wv.NEW_REQUEST, int(time.time())
    message.ProtocolVersion, message.KeyControlNonce = wv.PROTOCOL_VERSION, secrets.randbelow(2 ** 32 - 1)
    inner = message.SerializeToString()
    signed.Signature = device.private_key.sign(inner, padding.PSS(padding.MGF1(hashes.SHA1()), hashes.SHA1.digest_size), hashes.SHA1())
    return signed.SerializeToString(), inner
