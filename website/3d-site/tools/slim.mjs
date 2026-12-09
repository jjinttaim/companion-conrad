// Slim the web model: drop the off-plate power leads, then dedup + quantize (KHR_mesh_quantization, no decoder needed).
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, quantize, prune, weld } from '@gltf-transform/functions';
const [src, out] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src);
const root = doc.getRoot();
for (const n of root.listNodes()) {
  if (['Cable_USB-C_PiPower', 'Plug_USB-C_PiPower', 'Cable_DC9V_Adapter'].includes(n.getName())) n.dispose();
}
await doc.transform(prune(), dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH, PropertyType.TEXTURE] }), weld(), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12 }), prune());
await io.write(out, doc);
