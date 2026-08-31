# ---------- OUTFIT / SKINS PATCHER ----------
MARKER_RULES = [
    ("SetID", -10001, -269001),
    ("HairID", -10001, -269002),
    ("HeadAdditiveID", -10001, -269003),
    ("FaceID", -10001, -269004),
    ("ChestID", -10001, -269005),
    ("LegsID", -10001, -269006),
    ("FeetID", -10001, -269007),
    ("wSkinIDs", -10001, -14056),
    ("bSkinID", -10001, -14075),
]

def signed_varint64(n):
    v = n & ((1 << 64) - 1)
    out = bytearray()
    while v >= 0x80:
        out.append((v & 0x7f) | 0x80)
        v >>= 7
    out.append(v)
    return bytes(out)

def patch_marker(data, marker_name, old_value, new_value):
    search = b"\x88\x01" + signed_varint64(old_value)
    replace = b"\x88\x01" + signed_varint64(new_value)
    pos = 0
    while True:
        found = data.find(search, pos)
        if found < 0:
            return data, False
        marker_pos = found + len(search) + 94
        if data[marker_pos:marker_pos+len(marker_name)] == marker_name.encode():
            return data[:found] + replace + data[found+len(replace):], True
        pos = found + 1

def read_varint(data, pos):
    result=0
    shift=0
    start=pos
    while pos < len(data):
        b=data[pos]
        pos += 1
        result |= (b & 0x7f) << shift
        if not (b & 0x80):
            return result, pos, data[start:pos]
        shift += 7
    raise ValueError("Invalid varint")

def encode_varint(n):
    out=bytearray()
    n=int(n)
    while n >= 0x80:
        out.append((n & 0x7f) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)

def find_field(data, target):
    pos=0
    while pos < len(data):
        tag,pos,_=read_varint(data,pos)
        field=tag>>3
        wire=tag&7
        if wire==0:
            start=pos
            _,pos,raw=read_varint(data,pos)
            if field==target:
                return start,pos,raw,wire
        elif wire==1:
            if field==target: return pos,pos+8,data[pos:pos+8],wire
            pos += 8
        elif wire==2:
            length,p2,_=read_varint(data,pos)
            start=p2
            end=start+length
            if end>len(data): return None
            if field==target:
                return start,end,data[start:end],wire
            pos=end
        elif wire==5:
            if field==target: return pos,pos+4,data[pos:pos+4],wire
            pos += 4
        else:
            return None
    return None

def replace_range(data,start,end,new):
    return data[:start]+new+data[end:]

def patch_skins_zip(input_path, output_path):
    logs=[]
    with zipfile.ZipFile(input_path,"r") as zin:
        names=zin.namelist()
        slots={}
        for n in names:
            clean=n.rsplit("/",1)[-1]
            m=re.match(r"^ProjectData_slot_(\d+)\.bytes$",clean,re.I)
            if m: slots.setdefault(m.group(1),{})["pbytes"]=n
            m=re.match(r"^ProjectData_slot_(\d+)\.meta$",clean,re.I)
            if m: slots.setdefault(m.group(1),{})["meta"]=n
            m=re.match(r"^UserLevelData_(\d+)\.bytes$",clean,re.I)
            if m: slots.setdefault(m.group(1),{})["ul"]=n

        # تحقق من الملفات المطلوبة لكل Slot ولا تتجاهل النقص بصمت.
        missing=[]
        for slot, parts in sorted(slots.items(), key=lambda x:int(x[0])):
            for key, label in (("ul",f"UserLevelData_{slot}.bytes"),("meta",f"ProjectData_slot_{slot}.meta"),("pbytes",f"ProjectData_slot_{slot}.bytes")):
                if key not in parts:
                    missing.append(label)
        valid={k:v for k,v in slots.items() if all(x in v for x in ("ul","meta","pbytes"))}
        if missing:
            raise ValueError("ملف ناقص:\n" + "\n".join(f"• {x}" for x in missing))
        if not valid:
            raise ValueError("ملف السكنات لا يحتوي على ملفات Slot المطلوبة")

        with zipfile.ZipFile(output_path,"w",zipfile.ZIP_DEFLATED) as zout:
            for slot,s in valid.items():
                logs.append(f"STARTING PATCH SEQUENCE FOR SLOT: {slot}")
                ul=zin.read(s["ul"])
                pbytes=zin.read(s["pbytes"])
                meta=zin.read(s["meta"])

                old_ul_md5=hashlib.md5(ul).digest()
                ul_field=find_field(meta,19)
                if ul_field and ul_field[3]==2 and ul_field[2] != old_ul_md5:
                    logs.append(f"CRITICAL ERROR: USERLEVEL MD5 MISMATCH ON SLOT {slot}")
                    continue

                success=0
                fail=0
                for nm,oldv,newv in MARKER_RULES:
                    before=ul
                    ul,changed=patch_marker(ul,nm,oldv,newv)
                    if changed:
                        success += 1
                        logs.append(f"✓ {nm} Injected Successfully")
                    else:
                        fail += 1
                        logs.append(f"× {nm} Layer Skip")

                logs.append(f"SUCCESSFULLY PATCHED OUTFIT LAYERS: {success}")
                if fail:
                    logs.append(f"SKIPPED OUTFIT LAYERS: {fail}")

                # Repair metadata MD5 fields exactly like the original Netlify function.
                new_ul_md5=hashlib.md5(ul).digest()
                size_field=find_field(meta,15)
                if size_field:
                    meta=replace_range(meta,size_field[0],size_field[1],encode_varint(len(pbytes)))

                pmd5_field=find_field(meta,20)
                if pmd5_field and pmd5_field[3]==2:
                    meta=replace_range(meta,pmd5_field[0],pmd5_field[1],hashlib.md5(pbytes).digest())

                ulmd5_field=find_field(meta,19)
                if ulmd5_field and ulmd5_field[3]==2:
                    meta=replace_range(meta,ulmd5_field[0],ulmd5_field[1],new_ul_md5)

                zout.writestr(s["ul"].rsplit("/",1)[-1],ul)
                zout.writestr(s["pbytes"].rsplit("/",1)[-1],pbytes)
                zout.writestr(s["meta"].rsplit("/",1)[-1],meta)

    logs.append("PROCESS COMPLETE!")
    return logs

# ---------- TELEGRAM UI ----------

