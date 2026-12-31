export const state = ({stage}) => ({
  "start": "Inspect input",
  "no": "Invalid path",
  "yes": "Select local file",
  "work": "Prepare upload",
  "check": "Receive asset metadata",
  "done": "Report stored asset",
  "failed": "Report failed file"
})[stage];
export const group = ({stage}) => stage === "done" ? "Complete" :
  ["no","failed"].includes(stage) ? "Other path" : "In progress";
export const colors = {"In progress":"blue","Other path":"orange",Complete:"teal"};
export const step = (action, from, to) => ({
  TransferError: "Upload error",
  Gate: to.fileSelected ? "fileSelected" : "otherwise",
  Work: "proceed", Check: "check result",
  Finish: to.checked ? "pass" : "fail", Stop: "end",
})[action];
