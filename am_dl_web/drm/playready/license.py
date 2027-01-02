import base64
import binascii
import struct
from xml.etree import ElementTree

from cryptography.hazmat.primitives import cmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from am_dl_web.core.errors import ServiceError
from am_dl_web.drm.playready import curve, xmr

ECC_256, ECC_256_KZ, ECC_256_VIA_SYMMETRIC = 3, 4, 6
MAGIC = bytes.fromhex('7ee9ed4af773224f00b8ea7efb027cbb')


def licenses(answer):
    if answer[:4] == b'XMR\x00':
        return [answer]
    text = answer.strip()
    if text[:1] != b'<':
        return [base64.b64decode(text, validate=True)]
    if b'<!DOCTYPE' in text or b'<!ENTITY' in text:
        raise ValueError('unexpected XML declaration')
    found = []
    for element in ElementTree.fromstring(text).iter():
        if element.tag.rpartition('}')[2] == 'License':
            try:
                found.append(base64.b64decode((element.text or '').strip(), validate=True))
            except binascii.Error:
                pass
    return found


def ecb(key, data):
    encryptor = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    return encryptor.update(data) + encryptor.finalize()


def unwrap_scalable(license_, encrypted, key):
    data = license_.require(xmr.AUXILIARY_KEYS).data
    if struct.unpack_from('>H', data)[0] < 1 or len(data) < 22:
        raise ValueError('no auxiliary keys')
    prime = ecb(key, bytes(a ^ b for a, b in zip(key, MAGIC)))
    leaf = ecb(ecb(key, encrypted[128:144]), ecb(ecb(prime, data[6:22]), encrypted[144:]))
    return leaf[16:], leaf[:16]


def verify(license_, integrity_key):
    signature = license_.require(xmr.SIGNATURE)
    expected = xmr.sized(signature.data)
    for end in (signature.start, len(license_.raw) - 12 - len(expected)):
        mac = cmac.CMAC(algorithms.AES(integrity_key))
        mac.update(license_.raw[:max(end, 0)])
        if mac.finalize() == expected:
            return
    raise ValueError('license integrity check failed')


def open_license(device, raw):
    license_ = xmr.XmrLicense(raw)
    if xmr.sized(license_.require(xmr.DEVICE_KEY).data) != device.encryption_public:
        raise ValueError('license is for another device')
    data = license_.require(xmr.CONTENT_KEY).data
    if len(data) < 22:
        raise ValueError('content key object too short')
    cipher, length = struct.unpack_from('>HH', data, 18)
    encrypted, wrapped = data[22:], cipher == ECC_256_VIA_SYMMETRIC
    if length != len(encrypted) or cipher not in (ECC_256, ECC_256_KZ, ECC_256_VIA_SYMMETRIC):
        raise ValueError('unsupported content key object')
    if len(encrypted) < 176 if wrapped else len(encrypted) != 128:
        raise ValueError('unexpected encrypted key length')
    secret = curve.decrypt(device.encryption_key, encrypted[:128])
    integrity_key, key = secret[:16], secret[16:]
    if license_.find(xmr.AUXILIARY_KEYS) is not None:
        integrity_key, key = secret[::2], secret[1::2]
        if wrapped:
            key, integrity_key = unwrap_scalable(license_, encrypted, key)
    verify(license_, integrity_key)
    return key.hex()


def content_key(device, answer):
    reason = 'no licenses in response'
    try:
        for raw in licenses(answer):
            try:
                return open_license(device, raw)
            except (ValueError, struct.error, TypeError) as error:
                reason = str(error) if type(error) is ValueError else type(error).__name__
    except (ValueError, ElementTree.ParseError):
        reason = 'unrecognized license response'
    raise ServiceError('invalid playready license: ' + reason)
