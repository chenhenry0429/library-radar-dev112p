
import path from 'node:path';
import fs from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
const { Presentation, PresentationFile } = await import(pathToFileURL(path.join(process.env.RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);

const SKILL = process.env.T01_SLIDE_SKILL;
const RUNTIME_PY = process.env.T01_SLIDE_PY;
const helper = file => pathToFileURL(path.join(SKILL,'container_tools',file)).href;
const { makeSpeakerNotesParagraphs, finalizePresentation } = await import(helper('artifact_tool_utils.mjs'));
const { defineLayoutSlot, fillLayoutSlot } = await import(helper('native_layout_slots.mjs'));

const work = path.dirname(fileURLToPath(import.meta.url));
const workspace = path.resolve(work,'../..');
const output = path.join(workspace,'outputs','图书馆座位占用监测_T01结项答辩_含坐姿复测.pptx');
const renders = path.join(work,'renders');
await fs.mkdir(renders,{recursive:true});

const C = {
  paper:'#F5F7F4', ink:'#14272B', gray:'#42565B', muted:'#516A6D',
  teal:'#006D62', lightTeal:'#74E6D5', tealPanel:'#E0F0EA',
  plum:'#5A4A91', palePlum:'#EDE8F7',
  ochre:'#97511F', paleOchre:'#F8EADD',
  border:'#C9D5D1', cover:'#111D28', white:'#FFFFFF', light:'#CBD8DE'
};
const font = 'Microsoft YaHei';
const dims = {width:1280,height:720};
const presentation = Presentation.create({slideSize:dims});
const transparent = {style:'solid',fill:'none',width:0};
const position = (left,top,width,height) => ({left,top,width,height});
const ink = (size, options={}) => ({
  typeface:font, fontSize:size+'pt', color:C.ink, alignment:'left',
  verticalAlignment:'top', wrap:'none', autoFit:'none', insets:0, ...options
});
function text(slide,name,value,x,y,w,h,size,options={}) {
  const s=slide.shapes.add({name,geometry:'textbox',position:position(x,y,w,h),fill:'none',line:transparent});
  s.text=value;
  s.text.style=ink(size,options);
  return s;
}
function rect(slide,name,x,y,w,h,color) {
  return slide.shapes.add({name,geometry:'rect',position:position(x,y,w,h),fill:color,line:transparent});
}
function dot(slide,name,x,y,r,color) {
  return slide.shapes.add({name,geometry:'ellipse',position:position(x-r,y-r,r*2,r*2),fill:color,line:transparent});
}
function image(slide,file,alt,x,y,w,h,fit='contain') {
  const b=assets[file];
  slide.images.add({blob:b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),
    contentType:'image/png',alt,fit,position:position(x,y,w,h)});
}
function hr(slide,name,x,y,w,color=C.border) { rect(slide,name,x,y,w,2,color); }
function vr(slide,name,x,y,h,color=C.border) { rect(slide,name,x,y,2,h,color); }
function note(slide,cues,sources) {
  slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
}
function link(slide,name,label,url,x,y,w,h,size=13) {
  const item=text(slide,name,label,x,y,w,h,size,{bold:true,color:C.teal});
  const range=item.text.get(label);
  range.link={uri:url,isExternal:true};
  range.color=C.teal;
}
function source(slide,label) {
  text(slide,'Source',label,64,674,1152,26,10.5,{color:C.muted,italic:true});
}
function panelHeading(slide,name,value,x,y,w,color=C.ink) {
  text(slide,name,value,x,y,w,38,23,{color,bold:true});
}

const assets=Object.fromEntries(await Promise.all(
  ['cover.png','release.png','return.png','posture_demo.png'].map(async name=>[name,await fs.readFile(path.join(work,name))])
));
const repo='https://github.com/chenhenry0429/library-radar-dev112p';
const doc=(file)=>repo+'/blob/main/'+file.split('/').map(encodeURIComponent).join('/');
const data=(hash,id)=>repo+'/tree/'+hash+'/datasets/DEV112P_T01_test_data/live/'+id;
const roundNotes=doc('对接事宜/2026-12-01_B-C_T01真机复验交接.md');
const demoNotes=doc('对接事宜/2026-12-09_T01单座原型交付收口.md');
const finalNotes=doc('对接事宜/2026-12-12_T01单座占用原型结项说明.md');
const datapage=repo+'/blob/data/dev112p-t01-recordings/datasets/DEV112P_T01_test_data/README.md';
const postureReport=doc('C_cy071210_识别算法/outputs/posture-v01/posture_v01_diagnostics.md');
const postureRetest=doc('对接事宜/2026-12-13_B-C_T01坐姿补测交接.md');
const objReport=repo+'/blob/de5708b/C_cy071210_%E8%AF%86%E5%88%AB%E7%AE%97%E6%B3%95/outputs/v1.2.1/2026-12-03_book_chair_compare.md';
const releaseData=data('c7e429186706f13fb522ed1ef37b612a6c497f09','T01_20261201_101104');
const returnData=data('16ad5bb6857b69a4d969cb315784eae13aee3ce3','T01_20261201_110245');
const failureData=data('c7e429186706f13fb522ed1ef37b612a6c497f09','T01_20261201_095645');

const bodyMaster=presentation.masters.add('T01 正文');
const bodyLayout=presentation.layouts.add('正文');
bodyLayout.setParentLayoutId(bodyMaster.id);
const mainTitle=defineLayoutSlot(bodyLayout,{name:'Title',type:'title',index:0,
  position:position(64,58,1152,66),style:ink(34,{bold:true})});
const mainSubtitle=defineLayoutSlot(bodyLayout,{name:'Subtitle',type:'subtitle',index:1,
  position:position(64,134,1152,45),style:ink(16.5,{color:C.gray})});
function body(title,subtitle) {
  if(/[.。]$/.test(title)||/[.。]$/.test(subtitle)) throw Error('Heading has terminal punctuation');
  const slide=presentation.slides.add({layoutId:bodyLayout.id});
  slide.background.fill=C.paper;
  fillLayoutSlot(slide,mainTitle,title);
  fillLayoutSlot(slide,mainSubtitle,subtitle);
  return slide;
}

// Cover.
{
  const master=presentation.masters.add('T01 封面');
  const layout=presentation.layouts.add('封面');
  layout.setParentLayoutId(master.id);
  const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,
    position:position(68,194,668,176),style:ink(48,{bold:true,color:C.white})});
  const subtitle=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,
    position:position(70,388,658,55),style:ink(20,{color:C.lightTeal}),bodySubtitle:false});
  const slide=presentation.slides.add({layoutId:layout.id});
  slide.background.fill=C.cover;
  image(slide,'cover.png','图书馆自习座位场景示意',746,0,534,720,'cover');
  fillLayoutSlot(slide,title,'图书馆座位占用\n与坐姿提醒');
  fillLayoutSlot(slide,subtitle,'DEV112P 毫米波雷达单座原型');
  text(slide,'Presentation type','项目结项答辩',70,91,610,40,17,{color:C.light});
  text(slide,'Date','2026 年 12 月',70,627,500,34,14.5,{color:C.light,italic:true});
  rect(slide,'Scene caption backing',1130,657,128,34,C.cover);
  text(slide,'Scene caption','场景示意',1139,665,108,25,11,{color:C.white,alignment:'center'});
  note(slide,['大家好，我们展示的是一个图书馆单座原型。想解决的问题是，人暂时走开时怎么保留座位，又怎么在持续空座后把座位释放给下一位。'],
    ['项目结项记录 '+finalNotes,'封面场景为图像生成示意，现场证据见后续实测页。']);
}

// Architecture and decision chain.
{
  const s=body('雷达判断占用，页面管理座位','T01 的实时链路在同一台采集电脑上完成');
  const columns=[
    {x:64,w:346,h:'B  采集与解码',sub:'DEV112P / ONELAB',lines:['保存距离 FFT 的 I/Q 数据','保留有效 chirp 与会话信息'],color:C.teal},
    {x:467,w:346,h:'C  逐帧识别',sub:'M1 v1.2.1',lines:['奇偶 chirp 分开处理','以开场空座为参考，判断微动'],color:C.plum},
    {x:870,w:346,h:'A  页面与倒计时',sub:'座位状态机',lines:['确认有人，显示使用中','连续判空后进入离座等待'],color:C.teal},
  ];
  for(const [i,col] of columns.entries()){
    panelHeading(s,'Panel heading '+i,col.h,col.x,235,col.w,col.color);
    hr(s,'Section rule '+i,col.x,282,col.w);
    text(s,'Module '+i,col.sub,col.x,307,col.w,34,17,{color:C.gray,bold:true});
    col.lines.forEach((line,j)=>text(s,'Module role '+i+'-'+j,line,col.x,354+j*43,col.w,36,17));
  }
  for(const [i,x] of [424,827].entries()){
    rect(s,'Flow trunk '+i,x,255,20,3,C.muted);
    const chevron=s.shapes.add({name:'Arrow '+i,geometry:'chevron',position:position(x+17,249,12,15),fill:C.muted,line:transparent});
  }
  hr(s,'Ground-truth separator',64,500,1152);
  panelHeading(s,'Panel heading D','D  现场标注与验证',64,530,385,C.teal);
  text(s,'Ground truth description','用秒表独立记录实际动作，再核对页面状态和录制帧号。',465,533,750,40,17);
  source(s,'项目联调记录与算法能力说明');
  note(s,[
    'B 保存每帧的 I/Q 和有效 chirp 掩码，C 使用奇偶分链与开场空座参考输出占用判断。',
    'A 把逐帧状态变成用户可读的页面。离座等待期间如重新确认占用，取消倒计时，持续判空达到配置时长则释放。',
    'D 的现场秒表是动作依据。雷达帧号用于定位，两个时间轴有现场同步条件时才能作逐帧对齐。'
  ],['一键检测真机联调 '+doc('对接事宜/2026-11-24_A_B_C一键检测真机联调.md'),
     '算法能力说明 '+doc('C_cy071210_识别算法/seat-detection/CAPABILITIES_AND_KNOWN_ISSUES.md')]);
}

// Test scope.
{
  const s=body('验证覆盖典型动作与现场干扰','本次答辩采用 T01 单座复验，算法候选为 6b9e1fb');
  rect(s,'Archive background',64,215,337,369,C.tealPanel);
  text(s,'Archive count','40',88,247,282,138,74,{bold:true,color:C.teal});
  text(s,'Archive count label','段雷达录制已归档',91,384,287,41,20,{bold:true,color:C.teal});
  text(s,'Archive coverage','含正式实验、试录、复测\n及干扰对照',91,451,286,79,16,{color:C.gray});
  const groups=[
    ['验证范围','单座 T01。关键真机复验采用约 20 cm 原摆位。'],
    ['动作与干扰','入座、走远、回座，以及邻座、过道、椅子和物品。'],
    ['核对方法','现场秒表核对动作。逐帧回放核对 A 的状态与事件。']
  ];
  for(const [i,[name,detail]] of groups.entries()){
    const y=218+i*125;
    text(s,'Panel heading '+i,name,451,y,760,40,21,{bold:true,color:C.teal});
    text(s,'Coverage detail '+i,detail,451,y+49,762,37,17);
    if(i<2) hr(s,'Coverage separator '+i,451,y+101,765);
  }
  source(s,'DEV112P T01 数据索引与 12 月 1 日真机复验记录');
  note(s,['截至 12 月 13 日共归档 40 段录制，含试录、正式实验、复测和干扰对照。',
    '关键结果来自 12 月 1 日的 T01 原摆位复验。A 采用 0.60 置信度门槛、3 秒连续判空和 60 秒释放倒计时。',
    '回放复跑采用 A 当时实际收到的帧。演示事件位置使用雷达名义时间。'],
    ['统一数据索引 '+datapage,'T01 真机复验及现场配置 '+roundNotes]);
}

// True hardware case results.
{
  const s=body('两条真机录制验证了释放和回座','人持续离开时释放座位，倒计时内坐回时恢复使用');
  const cases=[
    {x:64,title:'实测 1  离座释放',frames:'A 收到 915 帧',image:'release.png',alt:'实测 1 在 168.0 秒的座位已释放画面',
      event1:'107.8 s   开始离座倒计时',event2:'168.0 s   目标座持续空置，释放',color:C.teal},
    {x:657,title:'实测 2  真人回座',frames:'A 收到 1,371 帧',image:'return.png',alt:'实测 2 在 162.3 秒恢复使用中的画面',
      event1:'136.4 s   开始离座倒计时',event2:'162.3 s   真人回座，恢复使用',color:C.plum}
  ];
  vr(s,'Case divider',627,215,408);
  for(const [i,c] of cases.entries()){
    panelHeading(s,'Panel heading '+i,c.title,c.x,220,550,c.color);
    text(s,'Received frames '+i,c.frames,c.x,271,520,32,14.5,{color:C.gray});
    image(s,c.image,c.alt,c.x,322,350,157);
    text(s,'Countdown time '+i,c.event1,c.x,506,550,37,17,{color:C.gray});
    text(s,'Outcome time '+i,c.event2,c.x,549,552,38,17,{bold:true,color:c.color});
  }
  text(s,'Clock note','页面时间用于定位回放。真人回座坐稳后，现场秒表记录 1.93 秒恢复占用。',64,625,1152,31,14,{color:C.gray});
  source(s,'12 月 1 日 T01 雷达实测回放与现场秒表');
  note(s,[
    '左图为实测 1 在雷达名义时间 167.958 秒、第 868 帧的页面截图；第 557 帧开始倒计时。',
    '右图为实测 2 在雷达名义时间 162.3465 秒、第 839 帧取消倒计时的页面截图。',
    '该次真人回座的 1.93 秒来自同一支现场秒表，167.23 减 165.30。讲解时称为单次案例读数。',
    '实测 2 后半段还有一次无人回座却恢复占用。下一页展示另一条异常录制。'
  ],['实测 1 数据与回放 '+releaseData,'实测 2 数据与现场秒表 '+returnData]);
}

// Failure evidence on same stopwatch axis.
{
  const s=body('空座期间曾误恢复占用','另一轮现场复验中，倒计时取消时桌边无人，桌椅未动');
  const times=[156.81,166.91,178.70,243.67];
  const marks=[
    {value:'156.81 s',desc:'首次开始倒计时',above:true,color:C.teal},
    {value:'166.91 s',desc:'无人回座，倒计时取消',above:false,color:C.ochre},
    {value:'178.70 s',desc:'再次开始倒计时',above:true,color:C.teal},
    {value:'243.67 s',desc:'座位最终释放',above:false,color:C.teal}
  ];
  const axis=341;
  const first=100,last=1168;
  const fx=t=>first+(last-first)*(t-times[0])/(times[3]-times[0]);
  rect(s,'Timeline axis',first,axis,last-first,4,C.border);
  rect(s,'False return interval',fx(times[1]),axis,fx(times[2])-fx(times[1]),4,C.ochre);
  marks.forEach((m,i)=>{
    const x=fx(times[i]), align=i===0?'left':i===3?'right':'center';
    const left=i===0?x-6:i===3?x-250:x-122;
    const labelY=m.above?235:389;
    dot(s,'Event point '+i,x,axis+2,8,m.color);
    vr(s,'Event leader '+i,x-1,m.above?317:353,m.above?18:22,m.color);
    text(s,'Stopwatch time '+i,m.value,left,labelY,250,42,23,{bold:true,color:m.color,alignment:align});
    text(s,'Field event '+i,m.desc,left,labelY+48,250,34,15.5,{color:C.gray,alignment:align});
  });
  rect(s,'Diagnosis background',64,545,1152,74,C.paleOchre);
  text(s,'Diagnosis note','书本和椅子对照均未复现这次异常的幅度下沉，误判触发原因仍待查。',86,569,1101,38,17,{color:C.ink});
  source(s,'12 月 1 日第一轮现场秒表与 12 月 3 日书本、椅子对照');
  note(s,[
    '这条是不同于前页两段的失败样本。所有标注都用同一支现场秒表，从录制开始累计。',
    '倒计时在 166.91 秒误取消后重新启动，最终 243.67 秒释放。A 页日志对应第 840、912、1223 帧。',
    '书本和椅子两组对照都含操作人进入覆盖区，波形未复现既往误恢复的幅度下沉。后续要继续隔离变量。'
  ],['第一次真机复验失败样本 '+failureData,'混合干扰波形对照 '+objReport]);
}

// Posture.
{
  const s=body('两种距离下的坐姿仍未可靠区分','12 月 13 日分别在 20 cm 和 40 cm 重复采集前倾、坐直与后靠');
  panelHeading(s,'Panel heading observed','实测 20 cm',64,216,540,C.teal);
  hr(s,'Posture observed rule',64,263,544);
  text(s,'Real posture method','M2 通过质量门，三次后靠均未检出。',64,286,550,34,17);
  text(s,'Real posture result','按实际坐正段重取参考，判对 7/12 段。',64,326,550,36,17);
  panelHeading(s,'Panel heading next','实测 40 cm',662,216,554,C.teal);
  hr(s,'Posture next rule',662,263,554);
  text(s,'Posture next action','M2 未通过质量门，12 段均为「未知」。',662,286,550,34,17);
  text(s,'Posture acceptance action','按实际坐正段重取参考，判对 6/12 段。',662,326,550,36,17);
  text(s,'Exhibit heading','模拟回放在 33.0 s 显示坐姿提醒',64,419,1152,37,19,{bold:true,color:C.ink});
  image(s,'posture_demo.png','模拟数据回放到 33.0 秒时，坐姿明显前倾，提醒状态已提醒',64,473,1152,133);
  source(s,'12 月 13 日坐姿补测、M2 v0.1 离线复跑与内置模拟数据');
  note(s,['两组各做三遍，每遍依次前倾、回正、后靠、回正。共 12 个稳定片段，其中 6 个为坐直。',
    'M2 的对比度在 20 cm 为 2.54，在 40 cm 为 0.43，门槛为 2.0。默认标定时间早于现场坐稳。',
    '重取参考的 7/12 和 6/12 来自零偏移下按片段多数帧判定的离线诊断。两组未实测秒表与雷达偏移，真实坐姿分类仍待独立验收。',
    '下图展示模拟数据下的提醒流程。现场真机展示沿用单座占用和离座的已有证据。'],
    ['12 月 13 日 20 cm 与 40 cm 实测与复跑 '+postureRetest,'M2 v0.1 算法诊断 '+postureReport]);
}

// Demo guide and handoff.
{
  const s=body('答辩演示与复核入口','离线包解压后打开 index.html，点击事件记录可跳到对应画面');
  const entries=[
    ['实测 1','离座释放','107.8 s 开始倒计时，168.0 s 已释放',C.teal],
    ['实测 2','真人回座','136.4 s 进入等待，162.3 s 恢复使用',C.plum],
    ['模拟演示','坐姿提醒','23.0 s 明显前倾，33.0 s 已提醒',C.ochre]
  ];
  for(const [i,[kind,title,desc,col]] of entries.entries()){
    const y=230+123*i;
    text(s,'Case type '+i,kind,64,y,170,40,20,{bold:true,color:col});
    text(s,'Case heading '+i,title,258,y-4,310,46,25,{bold:true,color:C.ink});
    text(s,'Case cue '+i,desc,572,y+3,644,34,16.5,{color:C.gray});
    hr(s,'Demo row divider '+i,64,y+78,1152);
  }
  link(s,'Project repository link','项目仓库',repo,64,591,150,34,14.5);
  link(s,'Results link','实测证据和结项说明',finalNotes,253,591,254,34,14.5);
  link(s,'Playback how-to link','A 的上台操作顺序',demoNotes,572,591,258,34,14.5);
  source(s,'演示时间来自离线页面的事件记录');
  note(s,[
    '现在切到离线页面。先演示实测 1 的离座等待与释放，然后切实测 2，展示真人回座后取消倒计时。',
    '第三段先指给导师看“模拟数据”标记，再跳到 33.0 秒，展示“已提醒”。',
    '若导师问到误判，可回到实测 2 点 243.0 秒，说明这是同一录制后半段的另一次空座误恢复。'
  ],['A 上台顺序和操作提示 '+demoNotes,'验收结论与对接记录 '+finalNotes]);
}

for(const [index,s] of presentation.slides.items.entries()){
  const png=await presentation.export({slide:s,format:'png',scale:1});
  await fs.writeFile(path.join(renders,'slide-'+String(index+1).padStart(2,'0')+'.png'), new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(work,'t01-draft.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidate);
const finalize=await finalizePresentation({
  workspaceDir:workspace,candidatePath:candidate,finalPath:output,
  explicitTotalSlideCount:7,pythonExecutable:RUNTIME_PY,
  integrityValidatorPath:path.join(SKILL,'container_tools','inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL,'container_tools','inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],
  fontPolicy:{basis:'design',families:[font]},
  verifyArtifactToolImport:true,
  receiptPath:path.join(work,'t01-posture-retest-receipt.json')
});
console.log(JSON.stringify({output:finalize.finalPath??output,slideCount:presentation.slides.items.length}));

