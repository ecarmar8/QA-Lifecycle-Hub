from app.agents.pipeline import local
from app.integrations import azdo, jira
from app.models.schemas import AnalysisRequest


def test_traceability_and_regression():
    req = AnalysisRequest(
        source="manual", external_id="PAY-1", title="Pago de factura",
        description="Reintento después de timeout. Contrato API-5.",
        acceptance_criteria=["Latencia p95 menor a 250 ms", "Importe máximo de 100 USD"],
        related_items=[{"key": "PAY-2", "direction": "inward"}],
        inventory=[{"id": "TC-40", "title": "Verificar pago", "stories": ["PAY-2"]},
                   {"id": "TC-99", "title": "Otro módulo", "stories": ["OTHER-9"]}],
    )
    result = local(req)
    assert {row["reference"] for row in result["traceability"]} >= {"CA-01", "CA-02", "PAY-2"}
    assert any(case["type"] == "No funcional · Rendimiento" for case in result["test_scenarios"])
    assert any(case["type"] == "Funcional · límites" for case in result["test_scenarios"])
    assert any("TC-40" in item for item in result["regression_recommendations"])
    assert all("TC-99" not in item for item in result["regression_recommendations"])
    assert any(item["item"].get("key") == "API-5" for item in result["dependencies"])


def test_jira_criteria_and_link_direction():
    field = {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Aprobar pago"}]}]}
    issue = {"key": "PAY-1", "names": {"customfield_111": "Acceptance Criteria"}, "fields": {
        "customfield_111": field, "issuelinks": [{"type": {"inward": "is blocked by"},
                                                "inwardIssue": {"key": "PAY-2"}}]}}
    result = jira.normalize(issue)
    assert result["acceptance_criteria"] == ["Aprobar pago"]
    assert result["related_items"][0]["link_type"] == "is blocked by"
    assert result["related_items"][0]["direction"] == "inward"


def test_azdo_html_criteria():
    result = azdo.normalize({"id": 42, "fields": {
        "Microsoft.VSTS.Common.AcceptanceCriteria": "<ul><li>Uno &amp; dos</li><li>Tres</li></ul>"
    }})
    assert result["acceptance_criteria"] == ["Uno & dos", "Tres"]
