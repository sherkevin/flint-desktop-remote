// Build a clean distribution directory; copy only public source and documentation.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const base=path.join(root,'.runtime');
await fs.mkdir(base,{recursive:true,mode:0o700});
const out=await fs.mkdtemp(path.join(base,'device-package-'));
const manifest=JSON.parse(await fs.readFile(path.join(root,'package.json'),'utf8'));
for(const item of ['src','docs','README.md','README.zh-CN.md','LICENSE','SECURITY.md']){
  await fs.cp(path.join(root,item),path.join(out,item),{recursive:true,errorOnExist:true,force:false});
}
const deviceManifest={
  name:'flint-remote-device-preview',
  version:manifest.version,
  description:'Consent-based read-only workspace MCP preview',
  private:true,type:'module',license:'MIT',engines:manifest.engines,
  bin:{'flint-remote':'src/cli.mjs'},
  dependencies:{...manifest.dependencies,'@wonderwhy-er/desktop-commander':'0.3.4'},
  files:['src/','docs/','README.md','README.zh-CN.md','SECURITY.md','LICENSE']
};
await fs.writeFile(path.join(out,'package.json'),JSON.stringify(deviceManifest,null,2)+'\n');
console.log(out);
