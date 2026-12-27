"""Set the CE clock default in the legacy Android profile of the MediaNav data.zip."""
from hashlib import sha256
from io import BytesIO
import struct
from zipfile import ZipFile, ZIP_DEFLATED
import zlib


DATA = 'upgrade/Storage Card4/NNG/data.zip'
PIN = '845461490d03b88b108c2e8e2680c5c62000e010749676303cf1dddad72ea5a8'
ANDROID = 'config/devices/android.ini'
MEDIA_NAV = 'config/devices/lge_ulc.ini'
PROVIDER = b'IOS_TIME_SYNCHRONIZER="WIN32_OS_TIME_SYNCHRONIZER"\r\n'


def patch(raw):
    if sha256(raw).hexdigest() != PIN:
        raise ValueError('Unexpected MediaNav data.zip')
    with ZipFile(BytesIO(raw)) as archive:
        info = archive.getinfo(ANDROID)
        original = archive.read(info)
        section = b'[modules]\r\n'
        assert original.count(section) == 1 and b'ios_time_synchronizer' not in original.lower()
        assert PROVIDER.decode() in archive.read(MEDIA_NAV).decode('utf-16')
        updated = original.replace(section, section + PROVIDER)

        # Preserve every other local ZIP record, including the original compressed
        # streams. This pinned ZIP32 archive has no data descriptors or extra fields.
        assert info.compress_type == ZIP_DEFLATED and not info.flag_bits and not info.extra
        encoder = zlib.compressobj(9, zlib.DEFLATED, -15)
        stream = encoder.compress(updated) + encoder.flush()
        sizes = (zlib.crc32(updated), len(stream), len(updated))
        start = info.header_offset + 30 + len(ANDROID)
        delta = len(stream) - info.compress_size
        result = bytearray(raw)
        result[start:start + info.compress_size] = stream
        struct.pack_into('<III', result, info.header_offset + 14, *sizes)

        directory = pos = archive.start_dir + delta
        for member in archive.infolist():
            assert result[pos:pos+4] == b'PK\x01\x02'
            offset = struct.unpack_from('<I', result, pos + 42)[0]
            assert offset == member.header_offset
            if member is info:
                struct.pack_into('<III', result, pos + 16, *sizes)
            elif offset > info.header_offset:
                struct.pack_into('<I', result, pos + 42, offset + delta)
            pos += 46 + sum(struct.unpack_from('<HHH', result, pos + 28))
        assert result[pos:pos+4] == b'PK\x05\x06' and pos + 22 == len(result)
        struct.pack_into('<I', result, pos + 16, directory)
        with ZipFile(BytesIO(result)) as check:
            assert check.namelist() == archive.namelist() and check.read(ANDROID) == updated
            assert all(check.read(n) == archive.read(n) for n in archive.namelist() if n != ANDROID)
        return bytes(result)
