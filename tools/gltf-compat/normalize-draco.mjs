/** Opt-in local converter, separate from the Python app and installer. */
import {createHash} from "node:crypto";
import {open,writeFile} from "node:fs/promises";
import {pathToFileURL} from "node:url";
import {NodeIO} from "@gltf-transform/core";
import {KHRDracoMeshCompression, EXTTextureWebP, KHRMaterialsUnlit} from "@gltf-transform/extensions";
import draco from "draco3dgltf";

const DRACO = "KHR_draco_mesh_compression";
const allowed = new Set([DRACO,"EXT_texture_webp","KHR_materials_unlit"]);
const maxInput = 48*1024*1024, maxOutput = 128*1024*1024;
const hash = data => createHash("sha256").update(data).digest("hex");
const isUInt = x => Number.isSafeInteger(x)&&x>=0;

export function assertEmbeddedStatic(data, maxBytes=maxInput) {
  const b=Buffer.from(data.buffer,data.byteOffset,data.byteLength);
  if(b.length<28||b.length>maxBytes||b.toString("ascii",0,4)!=="glTF"||b.readUInt32LE(4)!==2||b.readUInt32LE(8)!==b.length) throw Error("Expected a bounded binary glTF 2.0.");
  const length=b.readUInt32LE(12), bin=20+length;
  if(length>8*1024*1024||length%4!==0||bin+8>b.length||b.toString("ascii",16,20)!=="JSON"||b.readUInt32LE(bin)+bin+8!==b.length||b.toString("ascii",bin+4,bin+8)!=="BIN\0") throw Error("Malformed embedded GLB chunks.");
  const j=JSON.parse(b.toString("utf8",20,bin));
  const unknown=[...(j.extensionsRequired??[]),...(j.extensionsUsed??[])].filter(x=>!allowed.has(x));
  if(unknown.length) throw Error("Unsupported extensions: "+[...new Set(unknown)].join(", "));
  if(j.buffers?.length!==1||j.buffers[0].uri!==undefined||j.images?.some(x=>x.uri!==undefined)) throw Error("External or URI-backed resources are not accepted.");
  if(!isUInt(j.buffers[0].byteLength)||j.buffers[0].byteLength>b.readUInt32LE(bin)||b.readUInt32LE(bin)-j.buffers[0].byteLength>3) throw Error("Invalid embedded buffer length.");
  if(j.animations?.length||j.skins?.length) throw Error("Animation and skinning are outside this static converter's scope.");
  if((j.nodes?.length??0)>10000||(j.images?.length??0)>128||(j.bufferViews?.length??0)>10000||(j.accessors?.length??0)>25000) throw Error("Scene exceeds metadata limits.");
  for(const v of j.bufferViews??[]){
    const a=v.byteOffset??0,n=v.byteLength;
    if(v.buffer!==0||!isUInt(a)||!isUInt(n)||a+n>j.buffers[0].byteLength) throw Error("Embedded buffer view lies out of bounds.");
  }
  let elementCount=0, primitiveCount=0;
  for(const a of j.accessors??[]){
    if(!isUInt(a.count)||a.count>2_000_000||a.sparse) throw Error("Unsupported accessor count or sparse accessor.");
    elementCount+=a.count;
    if(elementCount>12_000_000) throw Error("Scene exceeds accessor budget.");
  }
  for(const m of j.meshes??[])for(const p of m.primitives??[]){
    if(++primitiveCount>10000||p.targets?.length||(p.mode??4)!==4) throw Error("Only bounded static triangle primitives are supported.");
  }
  if(!primitiveCount) throw Error("No triangle primitives.");
  return j;
}

function hArray(a){
  if(!a)return null;
  const x=a.getArray();
  if(!x)throw Error("A decoded accessor has no numeric array.");
  return [a.getCount(),a.getType(),a.getComponentType(),a.getNormalized(),hash(Buffer.from(x.buffer,x.byteOffset,x.byteLength))];
}

function snapshot(doc) {
  const r=doc.getRoot(), ms=r.listMeshes(), tex=r.listTextures(), mat=r.listMaterials(), nodes=r.listNodes();
  const textureInfo=x=>x ? [x.getTexCoord(),x.getMagFilter(),x.getMinFilter(),x.getWrapS(),x.getWrapT()] : null;
  return {
    geom:ms.map(m=>m.listPrimitives().map(p=>[p.getMode(),hArray(p.getIndices()),
      p.listSemantics().sort().map(k=>[k,hArray(p.getAttribute(k))]),mat.indexOf(p.getMaterial())])),
    material:mat.map(m=>[m.getBaseColorFactor(),tex.indexOf(m.getBaseColorTexture()),textureInfo(m.getBaseColorTextureInfo()),
      tex.indexOf(m.getMetallicRoughnessTexture()),m.getMetallicFactor(),m.getRoughnessFactor(),
      tex.indexOf(m.getNormalTexture()),tex.indexOf(m.getOcclusionTexture()),tex.indexOf(m.getEmissiveTexture()),
      m.getEmissiveFactor(),m.getAlphaMode(),m.getAlphaCutoff(),m.getDoubleSided()]),
    textures:tex.map(t=>[t.getMimeType(),t.getImage()?hash(t.getImage()):null]),
    nodes:nodes.map(n=>[n.getMatrix().map(x=>Math.round(x*1e12)/1e12),ms.indexOf(n.getMesh()),n.listChildren().map(x=>nodes.indexOf(x))]),
    scenes:r.listScenes().map(s=>s.listChildren().map(x=>nodes.indexOf(x))),
  };
}

export async function expandDraco(data) {
  const original=assertEmbeddedStatic(data);
  if(!(original.extensionsUsed??[]).includes(DRACO))throw Error("No Draco extension found; use the original file.");
  const io=new NodeIO()
    .registerExtensions([KHRDracoMeshCompression,EXTTextureWebP,KHRMaterialsUnlit])
    .registerDependencies({"draco3d.decoder":await draco.createDecoderModule()});
  const doc=await io.readBinary(data);
  const old=JSON.stringify(snapshot(doc));
  const extension=doc.getRoot().listExtensionsUsed().find(x=>x.extensionName===DRACO);
  if(!extension)throw Error("Draco decoder did not load the extension.");
  extension.dispose();
  const result=await io.writeBinary(doc);
  const after=assertEmbeddedStatic(result,maxOutput);
  if((after.extensionsUsed??[]).includes(DRACO)||(after.extensionsRequired??[]).includes(DRACO))throw Error("Output is still Draco-compressed.");
  const verify=JSON.stringify(snapshot(await io.readBinary(result)));
  if(old!==verify)throw Error("Decoded geometry, texture bindings or scene failed round-trip verification.");
  return {result,verified:{primitives:after.meshes.reduce((s,m)=>s+m.primitives.length,0),images:after.images?.length??0,extensionRemoved:DRACO,decodedRoundTripEqual:true}};
}

async function main() {
  const [input,output,...rest]=process.argv.slice(2);
  if(!input||!output||rest.length||!input.toLowerCase().endsWith(".glb")||!output.toLowerCase().endsWith(".glb"))
    throw Error("Usage: node normalize-draco.mjs input.glb output.glb (new output path)");
  const fd=await open(input,"r");
  let bytes;
  try{
    const stat=await fd.stat();
    if(!stat.isFile()||stat.size>maxInput)throw Error("Input must be an ordinary GLB no larger than 48 MiB.");
    bytes=Buffer.alloc(stat.size);
    let at=0;
    while(at<bytes.length){
      const {bytesRead}=await fd.read(bytes,at,bytes.length-at,at);
      if(!bytesRead)throw Error("Input changed during read.");
      at+=bytesRead;
    }
  }finally{await fd.close();}
  const {result,verified}=await expandDraco(bytes);
  await writeFile(output,result,{flag:"wx",mode:0o600});
  console.log(JSON.stringify(verified));
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  main().catch(e=>{console.error(e.message);process.exitCode=1;});
}
