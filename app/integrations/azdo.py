import base64
import os
from app.integrations.criteria import html_text, criteria_lines
from app.core.config import AZDO_ORG_URL,AZDO_PAT,AZDO_API_VERSION,AZDO_PROJECT
from app.integrations.http import request,IntegrationError
def configured():return bool(AZDO_ORG_URL and AZDO_PAT)
def headers():
 t=base64.b64encode(f':{AZDO_PAT}'.encode()).decode();return {'Authorization':f'Basic {t}','Accept':'application/json','Content-Type':'application/json'}
async def health():
 if not configured():return {'configured':False,'ok':False,'message':'Set AZDO_ORG_URL and AZDO_PAT in .env'}
 d=await request('GET',AZDO_ORG_URL+'/_apis/projects',headers=headers(),params={'api-version':AZDO_API_VERSION,'$top':1});return {'configured':True,'ok':True,'project_count':d.get('count',0)}
async def projects():
 if not configured():raise IntegrationError('Azure DevOps is not configured in .env')
 return await request('GET',AZDO_ORG_URL+'/_apis/projects',headers=headers(),params={'api-version':AZDO_API_VERSION,'$top':100})
async def workitems(ids):
 return await request('GET',AZDO_ORG_URL+'/_apis/wit/workitems',headers=headers(),params={'ids':','.join(map(str,ids)),'$expand':'relations','api-version':AZDO_API_VERSION})
async def query(project,wiql,top=50):
 if not configured():raise IntegrationError('Azure DevOps is not configured in .env')
 p=project or AZDO_PROJECT
 d=await request('POST',f'{AZDO_ORG_URL}/{p}/_apis/wit/wiql',headers=headers(),params={'api-version':AZDO_API_VERSION,'$top':top},json_body={'query':wiql})
 ids=[x['id'] for x in d.get('workItems',[])[:top]]
 return await workitems(ids) if ids else {'value':[]}
async def item(i):
 if not configured():raise IntegrationError('Azure DevOps is not configured in .env')
 return await request('GET',f'{AZDO_ORG_URL}/_apis/wit/workitems/{i}',headers=headers(),params={'$expand':'relations','api-version':AZDO_API_VERSION})
async def create_test(project, title, description, case=None, external_id=None):
 from html import escape
 from urllib.parse import quote
 from xml.etree.ElementTree import Element, SubElement, tostring

 if not configured():
  raise IntegrationError("Azure DevOps is not configured in .env")
 patch = [{"op": "add", "path": "/fields/System.Title", "value": title},
          {"op": "add", "path": "/fields/System.Description", "value": escape(description).replace("\n", "<br>")}]
 if case:
  steps = Element("steps", id="0", last="2")
  step = SubElement(steps, "step", id="2", type="ValidateStep")
  for field in ("steps", "expected_result"):
   SubElement(step, "parameterizedString", isformatted="true").text = escape(str(case.get(field, "")))
  SubElement(step, "description")
  patch.append({"op": "add", "path": "/fields/Microsoft.VSTS.TCM.Steps",
                "value": tostring(steps, encoding="unicode")})
 if external_id:
  patch.append({"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Related",
                "url": f"{AZDO_ORG_URL}/_apis/wit/workitems/{int(external_id)}"}})
 return await request("POST", f"{AZDO_ORG_URL}/{quote(project, safe='')}/_apis/wit/workitems/$Test%20Case",
                      headers={**headers(), "Content-Type": "application/json-patch+json"},
                      params={"api-version": AZDO_API_VERSION}, json_body=patch)

def normalize(x):
 f=x.get('fields',{});return {'source':'azdo','external_id':str(x.get('id','')),'title':f.get('System.Title','Untitled'),'description':html_text(f.get('System.Description')),'acceptance_criteria':criteria_lines(html_text(f.get(os.getenv('AZDO_ACCEPTANCE_FIELD', 'Microsoft.VSTS.Common.AcceptanceCriteria')))), 'raw_item':{'id':x.get('id'),'type':f.get('System.WorkItemType'),'state':f.get('System.State'),'project':f.get('System.TeamProject'),'url':x.get('url'),'rev':x.get('rev')},'related_items':x.get('relations',[]) or []}
async def update_item(item_id,patch):
 if not configured():raise IntegrationError('Azure DevOps is not configured in .env')
 return await request('PATCH',f'{AZDO_ORG_URL}/_apis/wit/workitems/{item_id}',headers={**headers(),'Content-Type':'application/json-patch+json'},params={'api-version':AZDO_API_VERSION},json_body=patch)


async def create_bug(project, draft):
 from html import escape
 from urllib.parse import quote

 description = "<br>".join(escape(f"{key}: {draft[key]}")
                            for key in ("environment", "build", "steps", "expected", "actual", "evidence"))
 patch = [
  {"op": "add", "path": "/fields/System.Title", "value": draft["title"]},
  {"op": "add", "path": "/fields/System.Description", "value": description},
  {"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Related",
     "url": f"{AZDO_ORG_URL}/_apis/wit/workitems/{int(draft['external_id'])}"}},
 ]
 return await request("POST", f"{AZDO_ORG_URL}/{quote(project, safe='')}/_apis/wit/workitems/$Bug",
                      headers={**headers(), "Content-Type": "application/json-patch+json"},
                      params={"api-version": AZDO_API_VERSION}, json_body=patch)
