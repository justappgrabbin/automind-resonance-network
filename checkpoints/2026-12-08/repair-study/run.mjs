import {readFile, mkdir, cp, symlink, lstat, writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import path from 'node:path';
import {UniversalRuntime} from '../spine/Synthia-Universal-Execution-Spine-v0.2.0/src/universal-runtime.mjs';
import {CapabilityMesh} from '../browser/Synthia-Universal-Browser-Execution-v1.3.7/src/integration/mesh-rule-synthesizer.js';
import {ExecutionLoopOrchestrator} from '../browser/Synthia-Universal-Browser-Execution-v1.3.7/src/integration/execution-loop-orchestrator.js';
import {AutomataIngestionExecutionKernel} from '../ingest/Synthia-Automata-Patch-v0.5.1/src/automata/index.mjs';
const root=path.dirname(new URL(import.meta.url).pathname), app=path.join(root,'chunxin-open-source-master');
const donor='/mnt/data/intake/biverse-partial/biverse-guide/web/node_modules';
await mkdir(path.join(app,'node_modules'),{recursive:true});
// Link each recovered dependency separately, never mutate donor directory.
const {readdir}=await import('node:fs/promises');
for(const name of await readdir(donor)){if(name.startsWith('.'))continue;const dest=path.join(app,'node_modules',name); if(!existsSync(dest)) await symlink(path.join(donor,name),dest);}
const artifact={name:'chunxin-open-source-master.zip',bytes:new Uint8Array(await readFile('/mnt/data/chunxin-open-source-master.zip'))};
const kernel=new AutomataIngestionExecutionKernel(); const session=await kernel.prepare(artifact);
const runtime=new UniversalRuntime();
const logs=[];
function run(cmd,args,cwd=app){const r=spawnSync(cmd,args,{cwd,encoding:'utf8',timeout:18000,maxBuffer:2e6,env:{...process.env,npm_config_fetch_retries:'0',npm_config_audit:'false',npm_config_fund:'false'}});return {command:[cmd,...args],code:r.status,stdout:r.stdout||'',stderr:r.stderr||'',error:r.error?.message||null};}
runtime.registerRuntimeAdapter({id:'local-node-project',kinds:['archive'],canRun:()=>existsSync(path.join(app,'package.json')),prepare:()=>({cwd:app}),execute:async()=>{const test=run('npm',['test']);const build=run('node',['node_modules/vite/bin/vite.js','build']); logs.push({test,build});const output=test.stderr+'\n'+build.stderr; const missing=[...new Set([...output.matchAll(/Cannot find (?:package|module) ['"]([^'"]+)['"]/g)].map(x=>x[1]))];return {ok:test.code===0&&build.code===0,engine:'Node '+process.version,stdout:[test.stdout,build.stdout],stderr:[test.stderr,build.stderr],returnValue:{testExit:test.code,buildExit:build.code,missing}};}});
const observe=async()=>{const result=await runtime.executeArtifact(artifact);const r=result.result?.returnValue||{};return {ok:result.ok,missingCapabilities:r.missing||[],progress:0,behaviorMatch:result.ok?1:0,engine:result.result?.engine,exitCodes:[r.testExit,r.buildExit],error:result.result?.stderr?.join('\n')};};
const mesh=new CapabilityMesh();
// Real local package manager, registered as capability, not an AI provider or replacement package.
mesh.register({id:'host:npm-lockfile-offline',labels:['npm','package','missing','@capacitor/core','@rollup/rollup-linux-x64-gnu','dependency','offline','lockfile'],provenance:{source:'installed npm executable, original project lockfile'},execute:async(state)=>{const cacheTrial=path.join(root,'locked-install');await mkdir(cacheTrial,{recursive:true});for(const f of ['package.json','package-lock.json']) await cp(path.join(app,f),path.join(cacheTrial,f));const r=run('npm',['ci','--offline','--ignore-scripts','--no-audit','--no-fund'],cacheTrial);logs.push({install:r});if(r.code===0){return {...state,installOK:true};}return {...state,installOK:false};}});
const engine=new ExecutionLoopOrchestrator({mesh,maxRepairs:1});
const result=await engine.execute({artifact,probe:observe,analyze:async()=>({behavior:['execute original npm tests and Vite build with locked dependencies'],units:session.plan.units.length,dependencies:session.plan.unresolvedDependencies}),retry:async({execute,priorObservation})=>{await execute({});const next=await observe();const prior=new Set(priorObservation.missingCapabilities);next.progress=prior.size? [...prior].filter(x=>!next.missingCapabilities.includes(x)).length/prior.size:0;return next;},verify:async o=>o.ok&&o.exitCodes.every(x=>x===0)});
const final=await kernel.finalize(session,{ok:result.ok,kind:'archive',path:result.path,error:result.observation?.error,unresolvedDependencies:result.observation?.missingCapabilities,result:{engine:'local-node-project',returnValue:result.observation?.exitCodes}});
const receipt={result,logs,automata:{units:session.plan.units.length,fieldCounts:session.fieldMap.counts,address:final.address,note:final.note},registeredAdapters:runtime.listRuntimeAdapters()};await writeFile(path.join(root,'combined-receipt.json'),JSON.stringify(receipt,null,2));console.log(JSON.stringify({ok:result.ok,path:result.path,units:session.plan.units.length,missing:result.observation?.missingCapabilities,trace:result.trace.map(x=>({phase:x.phase,ok:x.observation?.ok??x.synthesis?.ok,progress:x.observation?.progress})),install:logs.filter(x=>x.install).map(x=>({code:x.install.code,stderr:x.install.stderr.slice(0,600)})),exit:result.observation?.exitCodes},null,2));
