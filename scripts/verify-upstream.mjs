import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
const require=createRequire(import.meta.url);
const entry=process.env.FLINT_TEST_DC_ENTRY || require.resolve('@wonderwhy-er/desktop-commander/dist/index.js');
const result=spawnSync(process.execPath,['--test','test'],{
  stdio:'inherit',env:{...process.env,FLINT_TEST_DC_ENTRY:entry}
});
process.exitCode=result.status ?? 1;
