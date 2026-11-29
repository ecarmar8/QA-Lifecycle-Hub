from app.core.config import JIRA_BASE_URL,JIRA_TEST_ISSUE_TYPE,AZDO_PROJECT
from app.integrations import jira,azdo
from app.integrations.http import IntegrationError
async def publish(item):
 p=item['payload'];case=p.get('case',{});source=p.get('source');title=case.get('title') or item['title']
 desc=f"Requirement: {p.get('external_id','')} {p.get('requirement_title','')}\nPreconditions: {case.get('preconditions','')}\nSteps: {case.get('steps','')}\nExpected result: {case.get('expected_result','')}\nPriority: {case.get('priority','')}"
 if source=='jira':
  key=p.get('external_id','');project=p.get('project') or key.rpartition('-')[0]
  if not project:raise IntegrationError('Could not determine Jira project key from source issue.')
  fields={'project':{'key':project},'summary':title,'description':{'type':'doc','version':1,'content':[{'type':'paragraph','content':[{'type':'text','text':desc}]}]},'issuetype':{'name':JIRA_TEST_ISSUE_TYPE}}
  created=await jira.create(fields);return {'source':'jira','key':created.get('key'),'url':f'{JIRA_BASE_URL}/browse/{created.get("key")}'}
 if source=='azdo':
  project=p.get('project') or AZDO_PROJECT
  if not project:raise IntegrationError('Set AZDO_PROJECT or choose a project before publishing.')
  created=await azdo.create_test(project,title,desc,case,p.get('external_id'));return {'source':'azdo','id':created.get('id'),'url':created.get('_links',{}).get('html',{}).get('href')}
 raise IntegrationError('Only Jira- or Azure DevOps-originated cases can be published.')


async def publish_defect(item):
 draft = item["payload"]
 if draft["source"] == "jira":
  import os

  description = [f"{key}: {draft[key]}" for key in
                 ("external_id", "environment", "build", "steps", "expected", "actual", "evidence")]
  content = [{"type": "paragraph", "content": [{"type": "text", "text": line}]} for line in description]
  fields = {
   "project": {"key": draft["project"]},
   "issuetype": {"name": os.getenv("JIRA_BUG_ISSUE_TYPE", "Bug")},
   "summary": draft["title"],
   "description": {"type": "doc", "version": 1, "content": content},
  }
  created = await jira.create(fields)
  return {"source": "jira", "key": created["key"], "url": f"{JIRA_BASE_URL}/browse/{created['key']}"}
 created = await azdo.create_bug(draft["project"], draft)
 return {"source": "azdo", "id": created["id"], "url": created.get("_links", {}).get("html", {}).get("href")}
