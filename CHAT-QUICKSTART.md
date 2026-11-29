# Agentic QA Hub in chat

Load `QA-Hub-Chat.md` once as the agent or project instructions. If your chat only accepts pasted text, paste the file once at the start of the conversation and keep subsequent requests in that conversation. A repository-aware agent can instead use `.github/agents/qa-orchestrator.agent.md` with access to the `skills/` directory.

Then use short English commands:

- Find the user stories in Sprint 24 in Jira.
- Use skills 4, 5, 6, and 11 for all stories.
- Use skills 4 and 5 on PAY-101.
- Use skill 9 on this story. [Paste the story.]
- [Paste a new story.] The default review uses skills 2, 4, and 5.
- Show skills.

Discovery by ID or sprint needs an authorized Jira or Azure DevOps read connector in the selected client. Story text supplied in chat works with the embedded catalog. Both the active story set and the current story are tracked in the conversation. For a new conversation, load the instructions and provide or discover the story set again. Use supplied test logs with skill 11 when available. When logs are missing, it can identify the evidence needed to triage.

## Verify the agent workflow

1. Start a chat with the instructions loaded. Paste PAY-101 with acceptance criteria for 201, 200 and 409. Confirm it uses skills 2, 4, and 5 by default.
2. Enter “Use skills 4, 5, 6, and 11 for all stories.” Confirm the response lists the four selected skills, ties results to PAY-101, and requests failure evidence for triage if none was supplied.
3. Paste a second story prefixed by “Use skills 4 and 5 on this story.” Confirm the result addresses the second story only.
4. With a read connector configured, discover a sprint and then use “Use skills 4 and 5 for all stories.” Confirm coverage by comparing the response IDs with the discovery results.

## Find a skill number in VS Code

In the Explorer, open `SKILL-CATALOG.md` at the repository root. Click a skill name to open its instructions. The same number is shown near the top of its `SKILL.md`. In your configured agent chat, use the numbers from that table.

- Use skills 14, 15, 16, 17, 18, and 19 on this story.
- Use skills 5, 6, and 24 on PAY-101.
- Run a full STLC review for the active stories.

For a QA outage discussion, show skill 19 first. Ask whether QA can simulate a partner timeout with a test-owned stub and observe recovery. If the environment cannot provide that test, record the gap and owner. Skill 24 then defines measurable criteria, with proposed targets explicitly awaiting approval.
