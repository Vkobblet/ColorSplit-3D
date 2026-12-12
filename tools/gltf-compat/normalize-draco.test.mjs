import test from "node:test";
import assert from "node:assert/strict";
import {Document,NodeIO} from "@gltf-transform/core";
import {KHRDracoMeshCompression} from "@gltf-transform/extensions";
import draco from "draco3dgltf";
import {assertEmbeddedStatic,expandDraco} from "./normalize-draco.mjs";

async function sample(compressed) {
  const d=new Document(),b=d.createBuffer();
  const vertices=d.createAccessor().setType("VEC3").setArray(new Float32Array([0,0,0,1.3,0,0,0,1.1,0,0,0,1.5])).setBuffer(b);
  const uv=d.createAccessor().setType("VEC2").setArray(new Float32Array([0,0,1,0,0,1,.75,.75])).setBuffer(b);
  const indices=d.createAccessor().setType("SCALAR").setArray(new Uint16Array([0,2,1,0,1,3,1,2,3,2,0,3])).setBuffer(b);
  // Original synthetic scene; no third-party sample model is embedded.
  const tex=d.createTexture().setMimeType("image/png").setImage(Uint8Array.from(Buffer.from(
   "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0u8AAAAASUVORK5CYII=","base64")));
  const mat=d.createMaterial().setBaseColorFactor([.2,.7,.4,1]).setBaseColorTexture(tex);
  const prim=d.createPrimitive().setAttribute("POSITION",vertices).setAttribute("TEXCOORD_0",uv).setIndices(indices).setMaterial(mat);
  const mesh=d.createMesh().addPrimitive(prim);
  d.createScene().addChild(d.createNode().setMesh(mesh).setTranslation([1,2,3]));
  const io=new NodeIO();
  if(compressed){
    d.createExtension(KHRDracoMeshCompression).setRequired(true)
      .setEncoderOptions({method:KHRDracoMeshCompression.EncoderMethod.SEQUENTIAL});
    io.registerExtensions([KHRDracoMeshCompression])
      .registerDependencies({"draco3d.encoder":await draco.createEncoderModule()});
  }
  return io.writeBinary(d);
}

test("decodes Draco and verifies geometry, scene transforms, and embedded texture bytes",async()=>{
 const source=await sample(true), orig=assertEmbeddedStatic(source);
 assert.deepEqual(orig.extensionsRequired,["KHR_draco_mesh_compression"]);
 const {result,verified}=await expandDraco(source), target=assertEmbeddedStatic(result);
 assert.equal(verified.decodedRoundTripEqual,true);
 assert.equal(verified.images,1);
 assert.equal(verified.primitives,1);
 assert.equal(target.bufferViews[target.images[0].bufferView].byteLength,
              orig.bufferViews[orig.images[0].bufferView].byteLength);
 assert.equal(target.extensionsRequired?.includes("KHR_draco_mesh_compression")??false,false);
 assert.deepEqual(target.nodes[0].translation,[1,2,3]);
});

test("rejects uncompressed inputs and malformed headers instead of rewriting them",async()=>{
 await assert.rejects(expandDraco(await sample(false)),/No Draco extension/);
 const corrupted=Buffer.from(await sample(true));corrupted.writeUInt32LE(22,8);
 await assert.rejects(expandDraco(corrupted),/binary glTF/);
});

test("rejects URI-backed buffers before invoking the decoder",async()=>{
 const source=Buffer.from(await sample(true)),n=source.readUInt32LE(12),off=20+n;
 const header=JSON.parse(source.toString("utf8",20,off));
 header.buffers[0].uri="https://invalid.example/source.bin";
 let json=Buffer.from(JSON.stringify(header));
 json=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]);
 const prefix=Buffer.from(source.subarray(0,20));
 prefix.writeUInt32LE(20+json.length+source.length-off,8);
 prefix.writeUInt32LE(json.length,12);
 const bad=Buffer.concat([prefix,json,source.subarray(off)]);
 await assert.rejects(expandDraco(bad),/External or URI-backed/);
});
