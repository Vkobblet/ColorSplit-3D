"""Generate deterministic, original geometry controls (CC0-1.0)."""
from pathlib import Path
import json
import struct

CUBE_FACES = (0,2,1, 0,3,2, 4,5,6, 4,6,7, 0,1,5, 0,5,4,
              1,2,6, 1,6,5, 2,3,7, 2,7,6, 3,0,4, 3,4,7)
PALETTE = ((.85,.055,.04,1),(.03,.20,.8,1),(.95,.83,.03,1))

def make_control(out: Path, boxes: list, colors: list) -> None:
    g = {'asset':{'version':'2.0','generator':'ColorSplit-3D benchmark controls'},
         'buffers':[], 'bufferViews':[], 'accessors':[], 'materials':[],
         'nodes':[], 'meshes':[], 'scenes':[{'nodes':[]}], 'scene':0}
    buf = bytearray()
    for c in colors:
        g['materials'].append({'pbrMetallicRoughness':{'baseColorFactor':list(c)}})
    def accessor(data, component, count, kind, low=None, high=None):
        off = len(buf)
        buf.extend(data)
        while len(buf)%4:
            buf.append(0)
        v = len(g['bufferViews'])
        g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
        a = len(g['accessors'])
        item = {'bufferView':v,'componentType':component,'count':count,'type':kind}
        if low is not None:
            item.update(min=list(low),max=list(high))
        g['accessors'].append(item)
        return a
    for i, (low, high, color) in enumerate(boxes):
        x,y,z = low; X,Y,Z = high
        # Metres in source glTF; split engine chooses print size explicitly.
        xyz = ((x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z))
        p = accessor(struct.pack('<24f',*(c/1000 for pt in xyz for c in pt)),5126,8,'VEC3',
                     (c/1000 for c in low),(c/1000 for c in high))
        faces = CUBE_FACES
        same_base = lambda j: boxes[j][0][:2] == low[:2] and boxes[j][1][:2] == high[:2]
        omit_bottom = any(j != i and same_base(j) and boxes[j][1][2] == z for j in range(len(boxes)))
        omit_top = any(j != i and same_base(j) and boxes[j][0][2] == Z for j in range(len(boxes)))
        faces = (() if omit_bottom else faces[:6])+(() if omit_top else faces[6:12])+faces[12:]
        ind = accessor(struct.pack(f'<{len(faces)}H',*faces),5123,len(faces),'SCALAR')
        g['meshes'].append({'name':f'body-{i+1}','primitives':[{'attributes':{'POSITION':p},'indices':ind,'material':color}]})
        g['nodes'].append({'mesh':i})
        g['scenes'][0]['nodes'].append(i)
    g['buffers'].append({'byteLength':len(buf)})
    js = json.dumps(g,separators=(',',':'),sort_keys=True).encode()
    js += b' '*(-len(js)%4)
    out.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(buf))+
                    struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)

CONTROLS = {
    # One closed surface with a perfect planar color boundary: positive candidate.
    'control__stacked-two.glb': ([((0,0,0),(35,30,17),0),((0,0,17),(35,30,40),1)],PALETTE[:2]),
    # Three independently placed components; not a single assembled object.
    'control__disconnected-three.glb': ([((0,0,0),(15,15,12),0),((30,0,0),(43,15,20),1),((55,0,0),(65,15,30),2)],PALETTE),
    # Coincident contact plus a deliberately thin feature against a 0.4 mm nozzle.
    'control__thin-layer.glb': ([((0,0,0),(65,24,12),0),((0,0,12),(65,24,12.2),1),((0,0,12.2),(65,24,20),0)],PALETTE[:2]),
}

def generate(directory: Path):
    directory.mkdir(parents=True,exist_ok=True)
    for name,(boxes,colors) in CONTROLS.items():
        make_control(directory/name,boxes,colors)
