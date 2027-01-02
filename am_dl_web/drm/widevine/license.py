from cryptography.hazmat.primitives import cmac, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from am_dl_web.core.errors import ServiceError
from am_dl_web.drm.widevine import messages as wv


def encryption_key(session_key, request):
    mac = cmac.CMAC(algorithms.AES(session_key))
    mac.update(b'\x01ENCRYPTION\x00' + request + b'\x00\x00\x00\x80')
    return mac.finalize()


def content_key(device, request, answer):
    try:
        license_ = wv.SignedLicense.FromString(answer)
        oaep = padding.OAEP(padding.MGF1(hashes.SHA1()), hashes.SHA1(), None)
        key = encryption_key(device.private_key.decrypt(license_.SessionKey, oaep), request)
        found = []
        for item in license_.Msg.Key:
            if item.Type == wv.CONTENT_KEY:
                decryptor = Cipher(algorithms.AES(key), modes.CBC(item.Iv)).decryptor()
                padded = decryptor.update(item.Key) + decryptor.finalize()
                found.append(padded[:-padded[-1]].hex())
    except Exception as error:
        raise ServiceError(f'invalid widevine license ({type(error).__name__})') from None
    if len(found) != 1:
        raise ServiceError(f'widevine license has {len(found)} content keys')
    return found[0]
