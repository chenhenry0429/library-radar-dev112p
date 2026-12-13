
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const work=path.dirname(fileURLToPath(import.meta.url));
const workspace=path.resolve(work,'../..');
const skill=process.env.T01_SLIDE_SKILL;
const check=name=>path.join(skill,'container_tools',name);
const {finalizePresentation}=await import(pathToFileURL(check('artifact_tool_utils.mjs')).href);
const result=await finalizePresentation({
  workspaceDir:workspace,
  candidatePath:path.join(work,'t01-draft.pptx'),
  finalPath:path.join(workspace,'outputs','图书馆座位占用监测_T01结项答辩.pptx'),
  explicitTotalSlideCount:7,
  pythonExecutable:process.env.T01_SLIDE_PY,
  integrityValidatorPath:check('inspect_presentation_package_integrity.py'),
  layoutValidatorPath:check('inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],
  fontPolicy:{basis:'design',families:['Microsoft YaHei']},
  verifyArtifactToolImport:true,
  receiptPath:path.join(work,'t01-final-receipt.json')
});
console.log(JSON.stringify({path:result.finalPath,slides:result.firstPartyImport.slideCount,sha256:result.finalSha256}));

