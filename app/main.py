from contextlib import asynccontextmanager
import base64
import binascii
import hmac
import os
import re

from fastapi import FastAPI,HTTPException,Query,Request
from fastapi.responses import HTMLResponse,Response
from fastapi.staticfiles import StaticFiles
from app.core.config import STATIC_DIR,AZDO_PROJECT
from app.core.database import init_db,audit,review,rows,get_review,transition_review,save_import
from app.integrations import jira,azdo
from app.integrations.http import IntegrationError
from app.models.schemas import AnalysisRequest,SearchRequest,Decision,DefectDraft
from app.agents.pipeline import execute
from app.agents.triage import execute as execute_triage
from app.agents.evidence import execute as execute_evidence
from app.services.publishing import publish, publish_defect
from app.services.reports import html_report,pdf_report,xlsx_report
@asynccontextmanager
async def lifespan(app):
 init_db()
 yield


app=FastAPI(title='Agentic QA Hub Enterprise',version='2.3.0',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=str(STATIC_DIR)),name='static')
@app.middleware("http")
async def authenticate(request: Request, call_next):
 password = os.getenv("QA_REVIEWER_PASSWORD", "")
 reviewer = os.getenv("QA_REVIEWER_USER", "qa")
 request.state.reviewer = "local"
 if password:
  scheme, _, value = request.headers.get("authorization", "").partition(" ")
  try:
   supplied = base64.b64decode(value, validate=True) if scheme.lower() == "basic" else b""
  except binascii.Error:
   supplied = b""
  if not hmac.compare_digest(supplied, f"{reviewer}:{password}".encode()):
   return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="QA Hub"'})
  request.state.reviewer = reviewer
 if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
  origin = request.headers.get("origin")
  if origin and origin != str(request.base_url).rstrip("/"):
   return Response(status_code=403)
 return await call_next(request)

@app.get('/',response_class=HTMLResponse)
def home():return (STATIC_DIR/'index.html').read_text(encoding='utf-8')
@app.get('/api/health')
def health():return {'ok':True,'name':'Agentic QA Hub Enterprise','version':app.version}
@app.get('/api/integrations/status')
async def statuses():
 out={}
 for n,fn in [('jira',jira.health),('azdo',azdo.health)]:
  try:out[n]=await fn()
  except IntegrationError as e:out[n]={'configured':True,'ok':False,'message':str(e)}
 return out
@app.get('/api/jira/projects')
async def jira_projects():
 try:return await jira.projects()
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.get('/api/jira/search')
async def jira_search(project:str='',q:str='',limit:int=Query(50,ge=1,le=100)):
 jql=q.strip() or (f'project = "{project}" ORDER BY updated DESC' if project else 'ORDER BY updated DESC')
 try:return await jira.search(jql,limit)
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.get('/api/jira/issues/{key}')
async def jira_issue(key:str):
 try:return await jira.issue(key)
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.post('/api/jira/import/{key}')
async def jira_import(key:str):
 try:d=jira.normalize(await jira.issue(key))
 except IntegrationError as e:raise HTTPException(400,str(e))
 save_import('jira',key,d['title'],d);return d
@app.get('/api/azdo/projects')
async def azdo_projects():
 try:return await azdo.projects()
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.post('/api/azdo/query')
async def azdo_query(req:SearchRequest):
 p=req.project or AZDO_PROJECT;wiql=req.query.strip() or f"SELECT [System.Id], [System.Title], [System.WorkItemType], [System.State] FROM WorkItems WHERE [System.TeamProject] = '{p}' ORDER BY [System.ChangedDate] DESC"
 try:return await azdo.query(p,wiql,req.top)
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.get('/api/azdo/workitems/{item_id}')
async def azdo_item(item_id:int):
 try:return await azdo.item(item_id)
 except IntegrationError as e:raise HTTPException(400,str(e))
@app.post('/api/azdo/import/{item_id}')
async def azdo_import(item_id:int):
 try:d=azdo.normalize(await azdo.item(item_id))
 except IntegrationError as e:raise HTTPException(400,str(e))
 save_import('azdo',item_id,d['title'],d);return d
@app.post('/api/analysis/run')
def analysis(req: AnalysisRequest):
 if req.source != "manual":
  from app.core.database import get_import

  imported = get_import(req.source, req.external_id)
  if not imported:
   raise HTTPException(422, "Importa la historia antes de analizarla")
  req.raw_item = imported["raw_item"]
  req.related_items = imported["related_items"]
 return execute(req)
@app.post('/api/failure-triage')
def failure_triage(payload:dict):
 title=payload.get('title','').strip();log=payload.get('log','').strip()
 if len(title)<2 or len(log)<5:raise HTTPException(400,'title and log are required')
 return execute_triage(title,log,payload.get('expected',''),payload.get('actual',''))
@app.post('/api/evidence')
def evidence(payload:dict):
 title=payload.get('title','').strip()
 if len(title)<2:raise HTTPException(400,'title is required')
 return execute_evidence(title,payload.get('requirement',''),payload.get('test_cases',[]),payload.get('execution_results',[]),payload.get('notes',''))
@app.post('/api/updates/propose')
def propose_update(payload:dict):
 source=payload.get('source');external_id=str(payload.get('external_id',''));fields=payload.get('fields',{})
 if source not in ('jira','azdo') or not external_id or not fields:raise HTTPException(400,'source, external_id and fields are required')
 rid=review('update_external_item','Update '+source+' item '+external_id,{'source':source,'external_id':external_id,'fields':fields},source+':'+external_id)
 audit('external_update_proposed',{'review_id':rid,'source':source,'external_id':external_id});return {'review_id':rid,'status':'pending'}
@app.get('/api/reviews')
def reviews():return rows('reviews')
@app.post("/api/defects/propose")
async def propose_defect(draft: DefectDraft):
 try:
  if draft.source == "jira":
   if not re.fullmatch(r"[A-Z][A-Z0-9_]*-\d+", draft.external_id):
    raise HTTPException(422, "Clave Jira inválida")
   story = jira.normalize(await jira.issue(draft.external_id))
  else:
   if not draft.external_id.isdecimal():
    raise HTTPException(422, "ID de Azure DevOps inválido")
   story = azdo.normalize(await azdo.item(int(draft.external_id)))
 except IntegrationError as exc:
  raise HTTPException(400, str(exc)) from exc
 project = story["raw_item"].get("project")
 if not project:
  raise HTTPException(422, "La historia no tiene proyecto de destino")
 review_id = review("publish_defect", draft.title, {**draft.model_dump(), "project": project},
                    f"{draft.source}:{draft.external_id}")
 return {"review_id": review_id, "status": "pending"}


@app.post('/api/reviews/{rid}/approve')
async def approve(rid: int, req: Decision, request: Request):
 item = get_review(rid)
 if not item:
  raise HTTPException(404, "Revisión inexistente")
 kind = item["kind"]
 payload = item["payload"]
 note = f"{request.state.reviewer}: {req.reviewer_note}"
 parent_id = payload.get("analysis_review_id")
 if parent_id:
  parent = get_review(parent_id)
  if not parent or parent["status"] != "approved":
   raise HTTPException(409, "Aprueba primero el análisis de la historia")
 if kind not in {"publish_test_case", "update_external_item", "publish_defect"}:
  if not transition_review(rid, "pending", "approved", note):
   raise HTTPException(409, "La revisión ya fue procesada")
  return {"approved": True, "result": None}
 if os.getenv("QA_EXTERNAL_WRITES", "").lower() != "true" or len(os.getenv("QA_REVIEWER_PASSWORD", "")) < 16:
  raise HTTPException(403, "Configura QA_EXTERNAL_WRITES y una contraseña de al menos 16 caracteres")
 if not transition_review(rid, "pending", "publishing", note):
  raise HTTPException(409, "La revisión ya fue procesada")
 try:
  if kind == "publish_test_case":
   result = await publish(item)
  elif kind == "publish_defect":
   result = await publish_defect(item)
  elif payload["source"] == "jira":
   result = await jira.update_issue(payload["external_id"], payload["fields"])
  else:
   patch = [{"op": "add", "path": "/fields/" + key, "value": value}
            for key, value in payload["fields"].items()]
   result = await azdo.update_item(payload["external_id"], patch)
  audit("external_write_completed", {"review_id": rid, "result": result})
  transition_review(rid, "publishing", "approved", note)
 except Exception as exc:
  transition_review(rid, "publishing", "needs_reconciliation", note)
  audit("external_write_failed", {"review_id": rid, "error": type(exc).__name__})
  raise HTTPException(502, "Verifica el resultado en el sistema externo antes de preparar otro envío") from exc
 return {"approved": True, "result": result}


@app.post('/api/reviews/{rid}/reject')
def reject(rid: int, req: Decision, request: Request):
 if not get_review(rid):
  raise HTTPException(404, "Revisión inexistente")
 if not transition_review(rid, "pending", "rejected", f"{request.state.reviewer}: {req.reviewer_note}"):
  raise HTTPException(409, "La revisión ya fue procesada")
 return {"rejected": True}

@app.get('/api/audit')
def audit_events():return rows('audit')
@app.get('/api/runs')
def runs():return rows('runs')
@app.get('/api/reports/{fmt}')
def reports(fmt:str):
 rev,r=rows('reviews'),rows('runs')
 if fmt=='html':return HTMLResponse(html_report(rev,r))
 if fmt=='pdf':return Response(pdf_report(rev,r),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=agentic-qa-report.pdf'})
 if fmt=='xlsx':return Response(xlsx_report(rev,r),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=agentic-qa-report.xlsx'})
 raise HTTPException(404,'Use html, pdf or xlsx')
