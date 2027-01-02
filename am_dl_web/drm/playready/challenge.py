import base64
import hashlib
import re
import secrets
import time

from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from am_dl_web.drm.playready import curve

SERVER_KEY = (0xc8b6af16ee941aadaa5389b4af2c10e356be42af175ef3face93254e7b0b3d9b,
              0x982b27b5cb2341326e56aa857dbfd5c634ce2cf9ea74fca8f2af5957efeea562)
CLIENT_VERSION = '10.0.16384.10011'
PROTOCOL_VERSIONS = {'4.3.0.0': 5, '4.2.0.0': 4}
DSIG, XENC, PROTOCOLS = ('http://www.w3.org/2000/09/xmldsig#', 'http://www.w3.org/2001/04/xmlenc#',
                         'http://schemas.microsoft.com/DRM/2007/03/protocols')


def b64(data):
    return base64.b64encode(data).decode('ascii')


def protocol_version(header):
    version = re.search(r'version="([0-9.]+)"', header)
    return PROTOCOL_VERSIONS.get(version[1] if version else '', 1)


def client_data(certificate, key, iv):
    text = (f'<Data><CertificateChains><CertificateChain> {b64(certificate)} </CertificateChain></CertificateChains>'
            '<Features><Feature Name="AESCBC"></Feature><REE><AESCBCS></AESCBCS></REE></Features></Data>')
    padder = padding.PKCS7(128).padder()
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return iv + encryptor.update(padder.update(text.encode('ascii')) + padder.finalize()) + encryptor.finalize()


def license_acquisition(header, server_data, encrypted_client):
    return (f'<LA xmlns="{PROTOCOLS}" Id="SignedData" xml:space="preserve"><Version>{protocol_version(header)}</Version>'
            f'<ContentHeader>{header}</ContentHeader><CLIENTINFO><CLIENTVERSION>{CLIENT_VERSION}</CLIENTVERSION></CLIENTINFO>'
            f'<LicenseNonce>{b64(secrets.token_bytes(16))}</LicenseNonce><ClientTime>{int(time.time())}</ClientTime>'
            f'<EncryptedData xmlns="{XENC}" Type="{XENC}Element"><EncryptionMethod Algorithm="{XENC}aes128-cbc"></EncryptionMethod>'
            f'<KeyInfo xmlns="{DSIG}"><EncryptedKey xmlns="{XENC}"><EncryptionMethod Algorithm="{PROTOCOLS}#ecc256"></EncryptionMethod>'
            f'<KeyInfo xmlns="{DSIG}"><KeyName>WMRMServer</KeyName></KeyInfo>'
            f'<CipherData><CipherValue>{b64(server_data)}</CipherValue></CipherData></EncryptedKey></KeyInfo>'
            f'<CipherData><CipherValue>{b64(encrypted_client)}</CipherValue></CipherData></EncryptedData></LA>')


def signed_info(digest):
    return (f'<SignedInfo xmlns="{DSIG}">'
            '<CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"></CanonicalizationMethod>'
            f'<SignatureMethod Algorithm="{PROTOCOLS}#ecdsa-sha256"></SignatureMethod><Reference URI="#SignedData">'
            f'<DigestMethod Algorithm="{PROTOCOLS}#sha256"></DigestMethod><DigestValue>{b64(digest)}</DigestValue></Reference></SignedInfo>')


def sign(private, data):
    signature = ec.derive_private_key(private, ec.SECP256R1()).sign(data, ec.ECDSA(hashes.SHA256()))
    return b''.join(value.to_bytes(32, 'big') for value in decode_dss_signature(signature))


def build(device, header):
    session = ec.generate_private_key(ec.SECP256R1()).public_key().public_numbers()
    secret = session.x.to_bytes(32, 'big')
    request = license_acquisition(header, curve.encrypt(SERVER_KEY, (session.x, session.y)),
                                  client_data(device.certificate, secret[16:], secret[:16]))
    info = signed_info(hashlib.sha256(request.encode('utf-8')).digest())
    signature = (f'<Signature xmlns="{DSIG}">{info}<SignatureValue>{b64(sign(device.signing_key, info.encode("ascii")))}</SignatureValue>'
                 f'<KeyInfo xmlns="{DSIG}"><KeyValue><ECCKeyValue><PublicKey>{b64(device.signing_public)}</PublicKey></ECCKeyValue>'
                 '</KeyValue></KeyInfo></Signature>')
    return ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            'xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>'
            f'<AcquireLicense xmlns="{PROTOCOLS}"><challenge><Challenge xmlns="{PROTOCOLS}/messages">{request}{signature}'
            '</Challenge></challenge></AcquireLicense></soap:Body></soap:Envelope>').encode('utf-8')
