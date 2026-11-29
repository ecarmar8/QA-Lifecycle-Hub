import json

from pydantic import BaseModel, ValidationError

from app.agents.prompts import skill_prompt
from app.core.database import review,run
from app.core.ai_provider import json_completion

class Hypothesis(BaseModel):
    category: str
    severity: str
    log_clue: str
    possible_cause: str
    recommended_checks: str
    confidence: str


class TriageReport(BaseModel):
    summary: str
    failure_type: str
    hypotheses: list[Hypothesis]
    missing_information: list[str]
    recommended_priority: str


def local(title,log,expected='',actual=''):
 t=log.lower(); hs=[]
 def add(cat,sev,clue,cause,checks):hs.append({'category':cat,'severity':sev,'log_clue':clue,'possible_cause':cause,'recommended_checks':checks,'confidence':'Medium'})
 if any(x in t for x in ['timeout','timed out','504','connection refused']):add('Environment / Integration','High','Timeout or connection failure found in log','Service outage, network instability or timeout configuration may be involved','Check service health, dependency latency, network path, retry policy and correlation IDs.')
 if any(x in t for x in ['null','undefined','none','nullpointer','keyerror']):add('Application / Data','High','Null or missing-value indicator found','Unexpected missing data or unhandled null may be involved','Inspect payload, data setup, null handling and recent code changes.')
 if any(x in t for x in ['401','403','unauthorized','forbidden','token expired']):add('Authentication / Authorization','High','Authorization error found','Token, role, scope or permission configuration may be involved','Verify token validity, scopes, role mapping and test account permissions.')
 if any(x in t for x in ['assert','expected','actual','assertionerror']):add('Functional','Medium','Assertion or expected/actual mismatch found','Implementation may differ from business rule or test oracle/data may be wrong','Compare requirement version, expected result, actual response and test data.')
 if not hs:add('Unclassified','Medium','No known failure signature detected','Insufficient diagnostic information to infer a likely cause','Collect full stack trace, timestamp, build, environment, request ID and reproducible steps.')
 return {'summary':'Triage hypotheses generated; none is a confirmed root cause.','failure_type':hs[0]['category'],'hypotheses':hs,'missing_information':['Build/version and environment','Reproduction steps and test data reference','Full stack trace and correlation/request ID'],'recommended_priority':'High' if any(x['severity']=='High' for x in hs) else 'Medium','expected':expected,'actual':actual}
def execute(title, log, expected="", actual=""):
    context = json.dumps({"title": title, "log": log, "expected": expected, "actual": actual},
                         ensure_ascii=False)
    draft = json_completion(skill_prompt("failure-triage"), context, lambda: None)
    try:
        result = TriageReport.model_validate(draft).model_dump()
    except ValidationError:
        result = local(title, log, expected, actual)

    result.update(expected=expected, actual=actual)
    run_id = run("Failure Analyzer", title, result, "manual")
    review("failure_triage", "Review failure triage: " + title, result, "manual")
    return {"run_id": run_id, "result": result}
