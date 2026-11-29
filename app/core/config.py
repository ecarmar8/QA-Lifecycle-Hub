import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
BASE=Path(__file__).resolve().parents[2]
DATA_DIR=Path(os.getenv('DATA_DIR',BASE/'data')); DATA_DIR.mkdir(parents=True,exist_ok=True)
STATIC_DIR=BASE/'app'/'static'
AI_PROVIDER=os.getenv('AI_PROVIDER','local').lower(); ANTHROPIC_API_KEY=os.getenv('ANTHROPIC_API_KEY',''); ANTHROPIC_MODEL=os.getenv('ANTHROPIC_MODEL','claude-3-7-sonnet-latest')
JIRA_BASE_URL=os.getenv('JIRA_BASE_URL','').rstrip('/'); JIRA_EMAIL=os.getenv('JIRA_EMAIL',''); JIRA_API_TOKEN=os.getenv('JIRA_API_TOKEN',''); JIRA_TEST_ISSUE_TYPE=os.getenv('JIRA_TEST_ISSUE_TYPE','Task')
AZDO_ORG_URL=os.getenv('AZDO_ORG_URL','').rstrip('/'); AZDO_PROJECT=os.getenv('AZDO_PROJECT',''); AZDO_PAT=os.getenv('AZDO_PAT',''); AZDO_API_VERSION=os.getenv('AZDO_API_VERSION','7.1')
