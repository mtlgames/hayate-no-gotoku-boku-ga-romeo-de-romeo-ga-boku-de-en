"""No-edit repack into a comparison sink. Never emit an image or decode media."""
from dataclasses import replace
import hashlib
import struct

from tools import check_rom, nfp


def test_identity():
    check_rom.check()
    source = memoryview((check_rom.ROOT / 'rom/hayate.nds').read_bytes())
    fat, size = struct.unpack_from('<II', source, 0x48)
    files = list(struct.iter_unpack('<II', source[fat:fat + size]))
    assert len(files) == 11
    cursor = 0
    digest = hashlib.sha1()

    def compare(chunk):
        nonlocal cursor
        end = cursor + len(chunk)
        assert chunk == source[cursor:end], f'identity mismatch at span {cursor:#x}..{end:#x}'
        digest.update(chunk)
        cursor = end

    # Recompute FAT positions from archive lengths and 512-byte cart alignment.
    compare(source[:fat])
    position = files[0][0]
    archives = [source[a:b] for a, b in files]
    for archive in archives:
        end = position + len(archive)
        compare(struct.pack('<II', position, end))
        position = (end + 511) & ~511
    compare(source[fat + size:files[0][0]])

    total = 0
    for (begin, end), archive in zip(files, archives):
        assert cursor == begin
        count, table, start, seed = struct.unpack_from('<IIIQ', archive, 0x34)
        members = list(nfp.members(archive))
        total += len(members)
        offset = (table + count * nfp.ENTRY.size + 15) & ~15
        assert offset == start
        directory = bytearray()
        for member in members:
            directory.extend(replace(member, offset=offset).record())
            offset += len(member.raw)  # original stored extent includes padding
        assert offset == len(archive)
        compare(archive[:table])
        compare(nfp.transform(bytes(directory), seed))
        compare(archive[table + len(directory):start])
        for member in members:
            compare(member.raw)
        assert cursor == end
        compare(source[end:(end + 511) & ~511])
    assert total == 1716
    compare(source[cursor:])
    assert cursor == len(source)
    assert digest.digest() == hashlib.sha1(source).digest()
