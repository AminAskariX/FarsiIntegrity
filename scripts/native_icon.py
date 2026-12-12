"""Generate a deterministic source PNG for native preview bundling, stdlib only."""
from pathlib import Path
import struct
import zlib

def chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)

def generate(path):
    size=1024
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            # Geometric F with a mint integrity marker, transparent rounded square.
            dx=max(128-x,0,x-895); dy=max(128-y,0,y-895)
            if dx*dx+dy*dy>128*128:
                color=(0,0,0,0)
            elif (260<=x<405 and 238<=y<786) or (405<=x<758 and 238<=y<370) or (405<=x<660 and 450<=y<576):
                color=(223,245,242,255)
            elif (x-735)**2+(y-735)**2<=78**2:
                color=(103,186,170,255)
            else:
                color=(19,38,43,255)
            row.extend(color)
        rows.append(row)
    data=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows),9))+chunk(b"IEND",b"")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)

if __name__=="__main__":
    generate(Path(__file__).resolve().parents[1]/"studio"/"src-tauri"/"native-icon.png")
