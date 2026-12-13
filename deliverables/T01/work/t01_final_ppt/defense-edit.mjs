import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(dir,'../..');
const skill=process.env.T01_SLIDE_SKILL;
const {FileBlob,PresentationFile}=await import(pathToFileURL(path.join(process.env.RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const helper=n=>path.join(skill,'container_tools',n);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(helper('artifact_tool_utils.mjs')).href);
const src=path.join(root,'outputs','图书馆座位占用监测_T01结项答辩_含坐姿复测.pptx');
const fontPolicy={basis:'reference',families:['Microsoft YaHei'],referencePath:src,referenceSha256:'e15a82cf3b0fd1f8215c3cfcf05b5854077a779616291e4e17980108fd821d68'};
const p=await PresentationFile.importPptx(await FileBlob.load(src));
const info=(await p.inspect({select:'$.slides[*]',include:['index','layout','elements.name','elements.text','elements.id','notes.text']})).records;
const tmp=path.join(dir,'dec13-evening');
await fs.mkdir(tmp,{recursive:true});
if(process.argv.includes('--inspect')){
 console.log(p.masters.items.length, p.layouts.items.map(l=>l.name),p.slides.items[5].placeholders.summary());
 for(const s of info)console.log(s.index,s.layout.name,s.elements.filter(e=>e.text).map(e=>e.name+'='+e.text).join(' / '),[2,4,5].includes(s.index)?s.notes.text:'');
 process.exit(0);
}
const base='https://github.com/chenhenry0429/library-radar-dev112p/tree/ea27613ff73e870ad8d99ca33dc119fbe131f5bd/datasets/DEV112P_T01_test_data';
function change(slide,name,val){
 const hits=info[slide-1].elements.filter(e=>e.name===name);
 if(hits.length!==1)throw Error(name);
 p.resolve(hits[0].id).text.replace(hits[0].text,val);
}
function notes(slide,update,refs=[]){
 const [a,b]=info[slide-1].notes.text.split('\n\n\nSources\n');
 const cues=update(a.split('\n').slice(1));
 p.slides.items[slide-1].speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources:b.split('\n').concat(refs)});
}
change(3,'Archive count','42');
change(3,'Subtitle','T01 单座占用测试采用 M1 候选版 6b9e1fb，坐姿另做离线分析');
notes(3,c=>['截至 12 月 13 日共归档 42 段录制，含试录、正式实验、复测和干扰对照。其中当天有 5 段坐姿录制、1 段书本对照和 1 段椅子对照。',...c.slice(1)],['12 月 13 日归档清单 '+base+'/index.json']);
change(5,'Diagnosis note','12 月 3 日移动书本和椅子时，操作员也进入了雷达覆盖区。空座误判的原因仍待确认。');
notes(5,c=>c.concat(['12 月 13 日又补录了两次对照。操作员在覆盖区外拿走书本，另一轮将椅子前移 15 厘米。椅子组未打开页面，不能据此判断当时是否显示有人。']),['12 月 13 日单独移书、移椅录制 '+base+'/retests']);
change(6,'Title','雷达仍难稳定区分前倾、坐直和后靠');
change(6,'Subtitle','12 月 13 日共录了 5 段坐姿数据。以下选取两段，分别检查后靠漏判和时间对齐的影响');
change(6,'Panel heading observed','20 cm 实测，离线测试 M2');
change(6,'Real posture method','三次后靠，算法一次也没识别出来。');
change(6,'Real posture result','改用实际坐直片段作参考，12 段中判对 7 段。');
change(6,'Panel heading next','40 cm 复测，用晃板结束时刻对齐');
change(6,'Posture next action','中间一次晃板的结束时间相差 0.13 秒。');
change(6,'Posture acceptance action','每轮重新选取坐直参考后，三类信号仍有重叠。');
change(6,'Exhibit heading','真机坐姿保留「未知」，下图用模拟数据展示前倾提醒');
change(6,'Source','12 月 13 日 T01 坐姿补测和同步复核记录，提醒画面取自模拟回放第 33 秒');
notes(6,c=>[
 '左侧是 11:51 录制。离线 M2 的对比度为 2.54，超过门槛 2.0，但默认标定早于实际坐稳。手动修正参考、假设时间偏移为零后，12 段中判对 7 段。这个数字只描述这一段录制。',
 '中午的 40 cm 初测对比度只有 0.43，M2 返回未知。下午又做了两次同步复测。右侧展示 17:01 这组，用第一次和第三次晃板结束时刻对齐，第二次用于独立核对。0.13 秒只描述这个核对点。',
 '用第 2 至 4 个距离单元（bin 2–4）的幅度重心做探索分析，每次留一轮测试，初次判对 6 段，共 12 段。6 段坐直里有 5 段误判为后靠。逐轮重选参考后，三种坐姿的信号仍有重叠。',
 '两列使用不同的分析方法，不能据此比较两个距离的准确率。实时链路目前只判断占用。坐姿提醒用模拟数据展示，后续还需要独立录制验证。'
],['40 cm 同步核验与分段分析 '+base+'/retests/T01_20261213_170154_posture_sync']);
const candidatePath=path.join(tmp,'candidate.pptx');
await (await PresentationFile.exportPptx(p)).save(candidatePath);
const saved=await PresentationFile.importPptx(await FileBlob.load(candidatePath));
for(const [i,s] of saved.slides.items.entries()){
 const png=await saved.export({slide:s,format:'png',scale:1});
 await fs.writeFile(path.join(tmp,'slide-'+(i+1)+'.png'),new Uint8Array(await png.arrayBuffer()));
}
const result=await finalizePresentation({workspaceDir:root,candidatePath,sourcePresentationPath:src,finalPath:path.join(root,'outputs','T01单座监测_12月14日答辩版.pptx'),explicitTotalSlideCount:7,pythonExecutable:process.env.T01_SLIDE_PY,integrityValidatorPath:helper('inspect_presentation_package_integrity.py'),layoutValidatorPath:helper('inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','preserve'],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validation.json')});
console.log(result.finalPath);
