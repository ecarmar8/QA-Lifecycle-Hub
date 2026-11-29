import base64
import os
from urllib.parse import quote
from app.integrations.criteria import adf_text, criteria_lines
from app.core.config import JIRA_BASE_URL,JIRA_EMAIL,JIRA_API_TOKEN
from app.integrations.http import request,IntegrationError
def configured():return bool(JIRA_BASE_URL and JIRA_EMAIL and JIRA_API_TOKEN)
def headers():
 t=base64.b64encode(f'{JIRA_EMAIL}:{JIRA_API_TOKEN}'.encode()).decode();return {'Authorization':f'Basic {t}','Accept':'application/json','Content-Type':'application/json'}
async def health():
 if not configured():return {'configured':False,'ok':False,'message':'Set JIRA_BASE_URL, JIRA_EMAIL and JIRA_API_TOKEN in .env'}
 d=await request('GET',JIRA_BASE_URL+'/rest/api/3/myself',headers=headers());return {'configured':True,'ok':True,'display_name':d.get('displayName','Jira user')}
async def projects():
 if not configured():raise IntegrationError('Jira is not configured in .env')
 return await request('GET',JIRA_BASE_URL+'/rest/api/3/project/search',headers=headers(),params={'maxResults':100})
async def search(jql,limit=50):
 if not configured():raise IntegrationError('Jira is not configured in .env')
 return await request('GET',JIRA_BASE_URL+'/rest/api/3/search/jql',headers=headers(),params={'jql':jql,'maxResults':limit,'fields':'summary,description,issuetype,status,priority,assignee,labels,issuelinks,parent,updated'})
async def issue(key):
 if not configured():raise IntegrationError('Jira is not configured in .env')
 return await request('GET',f'{JIRA_BASE_URL}/rest/api/3/issue/{quote(key, safe='')}',headers=headers(),params={'fields':'*all','expand':'names'})
async def create(fields):return await request('POST',JIRA_BASE_URL+'/rest/api/3/issue',headers=headers(),json_body={'fields':fields})
def normalize(item):
 fields = item.get("fields", {})
 links = []
 for link in fields.get("issuelinks") or []:
  for direction in ("inward", "outward"):
   other = link.get(direction + "Issue")
   if other:
    links.append({"key": other.get("key"), "summary": other.get("fields", {}).get("summary", ""),
                  "direction": direction, "link_type": link.get("type", {}).get(direction, "related")})
 if parent := fields.get("parent"):
  links.append({"key": parent.get("key"), "direction": "parent", "link_type": "parent"})
 field = os.getenv("JIRA_ACCEPTANCE_FIELD", "")
 if not field:
  field = next((key for key, label in item.get("names", {}).items()
                if label.casefold() in {"acceptance criteria", "criterios de aceptación"}), "")
 return {
  "source": "jira", "external_id": item.get("key", ""), "title": fields.get("summary", "Untitled"),
  "description": adf_text(fields.get("description")).strip(),
  "acceptance_criteria": criteria_lines(adf_text(fields.get(field))),
  "related_items": links,
  "raw_item": {"project": (fields.get("project") or {}).get("key"),
               "updated": fields.get("updated"), "acceptance_field": field}
 }
async def update_issue(key,fields):
 if not configured():raise IntegrationError('Jira is not configured in .env')
 return await request('PUT',f'{JIRA_BASE_URL}/rest/api/3/issue/{quote(key, safe='')}',headers=headers(),json_body={'fields':fields})
