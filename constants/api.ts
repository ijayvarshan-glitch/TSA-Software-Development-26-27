const API_URL = process.env.EXPO_PUBLIC_API_URL;
const WS_URL = process.env.EXPO_PUBLIC_WS_URL;
if (!API_URL || !WS_URL) throw new Error('Missing EXPO_PUBLIC_API_URL or EXPO_PUBLIC_WS_URL. Check your project .env file and restart Expo.');
export { API_URL, WS_URL };
export async function checkBackend() { const response=await fetch(`${API_URL}/health`); if(!response.ok) throw new Error('Backend health check failed.'); return response.json(); }
export async function uploadPdf(asset:{uri:string;name:string;mimeType?:string|null}) {
 const form=new FormData();
 if(typeof document!=='undefined'){const local=await fetch(asset.uri);if(!local.ok)throw new Error('Could not read the selected PDF.');form.append('file',await local.blob(),asset.name);}
 else form.append('file',{uri:asset.uri,name:asset.name,type:asset.mimeType||'application/pdf'} as unknown as Blob);
 const response=await fetch(`${API_URL}/api/documents/upload`,{method:'POST',body:form});const payload=await response.json().catch(()=>null);if(!response.ok)throw new Error(payload?.detail||`Upload failed (${response.status}).`);
 return payload as {lesson_id:string;document_id:string;filename:string;page_count:number;lesson:RecallLesson};
}
export async function createSampleLesson() {
 const response=await fetch(`${API_URL}/api/documents/sample`,{method:'POST'});
 const payload=await response.json().catch(()=>null);
 if(!response.ok)throw new Error(payload?.detail||'Could not process the included sample PDF.');
 return payload as {lesson_id:string;document_id:string;filename:string;page_count:number;lesson:RecallLesson};
}
export type DiagramElement={id:string;kind:'rectangle'|'rounded_rectangle'|'circle'|'ellipse'|'line'|'arrow'|'text'|'polygon';x?:number;y?:number;width?:number;height?:number;radius?:number;x1?:number;y1?:number;x2?:number;y2?:number;label?:string;label_x?:number;label_y?:number;text?:string;points?:string;fill?:string;stroke?:string;strokeWidth?:number};
export type WhiteboardBlock=
 |{type:'heading'|'paragraph'|'equation'|'highlight';text:string}
 |{type:'bullet_list';items:string[]}|{type:'callout';title:string;text:string}|{type:'step';text:string;number?:number}
 |{type:'source_reference';pages:number[]}|{type:'diagram';diagram_type:string;title:string;description?:string;illustrative?:boolean;coordinate_system:{width:number;height:number};elements:DiagramElement[]};
export type TeachingStep={id:string;narration:string;board:WhiteboardBlock;pace_ms?:number};
export type RecallScene={id:string;title:string;objective:string;explanation:string;source_pages:number[];evidence_strength?:string;evidence_type?:string;teaching_steps?:TeachingStep[];checkpoint?:{prompt:string;source_pages:number[]}};
export type RecallLesson={lesson_id:string;document_id:string;title:string;scenes:RecallScene[];scene_count:number;source_page_count:number;analysis_method:string;lesson_method?:string;limitations:string[]};
export function createClassroomSocket(lessonId:string){return new WebSocket(`${WS_URL}/ws/classroom/${encodeURIComponent(lessonId)}`);}
