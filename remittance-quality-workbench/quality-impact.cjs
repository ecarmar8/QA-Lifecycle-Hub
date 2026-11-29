const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const escape = (value = '') => String(value).replace(/[&<>"']/g, character =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
const high = ({ severity }) => ['Critical', 'High'].includes(severity);
const percent = (part, total) => total ? Math.round(part / total * 100) + '%' : 'N/A';
const state = status => ['Mitigated', 'Verified before release'].includes(status) ? 'good'
  : status === 'Escaped to production' ? 'bad' : 'warn';

function validate(report) {
  const allowed = {
    risks: ['Mitigated', 'Open', 'Accepted', 'Unknown'],
    defects: ['Verified before release', 'Escaped to production', 'Open'],
  };
  for (const key of ['release', 'window', 'source']) {
    if (typeof report?.[key] !== 'string' || !report[key].trim()) throw new Error('Missing ' + key);
  }
  for (const [group, statuses] of Object.entries(allowed)) {
    if (!Array.isArray(report[group])) throw new Error('Expected an array for ' + group);
    const ids = new Set();
    for (const row of report[group]) {
      if (!row || ['id', 'item', 'evidence'].some(key => typeof row[key] !== 'string' || !row[key].trim()) ||
        !statuses.includes(row.status) || !['Critical', 'High', 'Medium', 'Low'].includes(row.severity) || ids.has(row.id.trim())) {
        throw new Error('Invalid or duplicate entry in ' + group);
      }
      ids.add(row.id.trim());
    }
  }
}

function renderQualityImpact(report, { standalone = false } = {}) {
  validate(report);
  const criticalRisks = report.risks.filter(high);
  const verifiedRisks = criticalRisks.filter(row => row.status === 'Mitigated').length;
  const residual = criticalRisks.length - verifiedRisks;
  const contained = report.defects.filter(row => row.status === 'Verified before release');
  const escaped = report.defects.filter(row => row.status === 'Escaped to production');
  const resolved = contained.length + escaped.length;
  const productionComplete = report.productionEvidenceComplete === true;
  const gaps = Array.isArray(report.missingEvidence) ? report.missingEvidence : [];
  const metrics = [
    ['High-priority risks mitigated', percent(verifiedRisks, criticalRisks.length), 'Verified mitigated high or critical risks ÷ all high or critical risks × 100', verifiedRisks + ' of ' + criticalRisks.length + ' risks', residual ? 'warn' : 'good'],
    ['Residual high-priority risks', residual, 'High or critical risks − verified mitigated high or critical risks', 'Includes open, accepted and unknown risks', residual ? 'warn' : 'good'],
    ['Defects caught and verified before release', contained.length, 'Count of distinct QA defects fixed and retested before release', contained.filter(high).length + ' high or critical', 'good'],
    ['Production defect escape rate', productionComplete ? percent(escaped.length, resolved) : 'N/A', 'Escaped defects ÷ (verified pre-release defects + escaped defects) × 100', productionComplete ? escaped.length + ' escaped of ' + resolved + ' classified defects' : 'Production evidence incomplete', escaped.length ? 'bad' : 'good'],
  ];
  const chartData = [
    [verifiedRisks, criticalRisks.length, 'High or critical risks'],
    [residual, criticalRisks.length, 'High or critical risks'],
    [contained.length, report.defects.length, 'All logged defects'],
    [escaped.length, productionComplete ? resolved : 0, 'Classified defects with complete production evidence'],
  ];
  const segments = [
    ['Verified before release', contained.length, 'good'],
    ['Escaped to production', escaped.length, 'bad'],
    ['Open', report.defects.length - resolved, 'warn'],
  ];
  const rows = [...report.risks, ...report.defects].map(row =>
    '<tr><td><strong>' + escape(row.id) + '</strong></td><td>' + escape(row.item) +
    '</td><td>' + escape(row.severity) + '</td><td><span class="pill ' + state(row.status) + '">' +
    escape(row.status) + '</span></td><td>' + escape(row.evidence) + (Array.isArray(row.caseIds) && row.caseIds.length ? '<br><small>Test cases: ' + escape(row.caseIds.join(', ')) + '</small>' : '') + '</td></tr>').join('');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>QA Impact | ${escape(report.release)}</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f0f4f8;color:#152b40;font:16px/1.55 system-ui,sans-serif}
header{background:#10283e;color:#fff;padding:34px 0}main,.wrap{width:min(1120px,94%);margin:auto}main{padding:22px 0 40px}
h1{font-size:clamp(2rem,5vw,3.2rem);margin:.2em 0}h2{margin:0 0 14px}p{margin:4px 0 10px}
header a{color:#bfe6fa}main section{margin-bottom:18px}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
article,.surface{background:white;border:1px solid #dae3ed;border-radius:14px;padding:18px;box-shadow:0 6px 20px #142b4410}
article h2{font-size:1rem;margin-bottom:12px}.cards{grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr))}.metric{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:center}.metric .formula{border:0;border-left:1px solid #dbe4ef;padding:0 0 0 12px}.meter{height:12px;margin:10px 0 4px;background:#e7edf4;border-radius:16px;overflow:hidden}.meter span{display:block;height:100%;border-radius:16px}.meter .good{background:#218451}.meter .warn{background:#d49a11}.meter .bad{background:#b22e4b}@media(max-width:360px){.metric{grid-template-columns:1fr}.metric .formula{border-left:0;padding-left:0}}.value{font-size:2.5rem;font-weight:750}.formula{font-size:.84rem;color:#334b64;border-top:1px solid #e1e8f0;padding-top:9px}
.pill{display:inline-block;border-radius:20px;padding:3px 9px;font-size:.84rem;font-weight:700}
.good{background:#d9f4e5;color:#145a39}.warn{background:#fff0ba;color:#694800}.bad{background:#fce0e6;color:#891a35}
.bar{display:flex;min-height:27px;border-radius:7px;overflow:hidden;background:#e7edf4;margin:12px 0}
.segment.good{background:#218451}.segment.warn{background:#d49a11}.segment.bad{background:#b22e4b}
.legend{display:flex;gap:10px;flex-wrap:wrap}.table{overflow:auto}table{border-collapse:collapse;width:100%;min-width:680px}
th,td{text-align:left;padding:12px;border-bottom:1px solid #dbe4ef}th{background:#e9f0f8}tbody tr:nth-child(even){background:#f7f9fc}
small{display:block;color:#334b64}@media print{body{background:#fff}header,article,.surface,.segment,.pill{print-color-adjust:exact}article,.surface{break-inside:avoid}}
</style></head><body>
<header><div class="wrap">${standalone ? '' : '<a href="/">Back to workbench</a>'}
<h1>Quality impact report</h1><p>${escape(report.release)} · ${escape(report.window)}</p><strong>${escape(report.source)}</strong></div></header>
<main>
<section class="cards" aria-label="Management indicators">${metrics.map(([title, value, formula, note, tone], index) => {
  const [count, total, basis] = chartData[index];
  const label = total ? count + ' of ' + total + ' · ' + basis : 'No records in ' + basis.toLowerCase();
  const chart = total ? '<div class="meter" role="img" aria-label="' + escape(label) + '" title="' +
    escape(label) + '"><span class="' + tone + '" style="width:' + (count / total * 100) + '%"></span></div>' : '';
  return '<article><h2>' + escape(title) + '</h2><div class="metric"><div><span class="value pill ' +
    (total ? tone : 'warn') + '">' + escape(value) + '</span>' + chart + '<small>' + escape(label) +
    '</small><p>' + escape(note) + '</p></div><p class="formula"><strong>Formula</strong><br>' +
    escape(formula) + '</p></div></article>';
}).join('')}</section>
${gaps.length ? '<section class="surface"><h2>Evidence gaps</h2><ul>' + gaps.map(gap => '<li>' + escape(gap) + '</li>').join('') + '</ul></section>' : ''}
<section class="surface"><h2>Defect outcomes</h2><div class="bar" aria-label="Defect outcome distribution">${segments.filter(([, count]) => count)
  .map(([label, count, tone]) => '<span class="segment ' + tone + '" style="flex:' + count + '" title="' +
    escape(label + ': ' + count + ' (' + percent(count, report.defects.length) + ')') + '"></span>').join('')}</div>
<div class="legend">${segments.map(([label, count, tone]) =>
  '<span class="pill ' + tone + '">' + escape(label + ' · ' + count + ' · ' + percent(count, report.defects.length)) + '</span>').join('')}</div></section>
<section class="surface"><h2>Risk and defect evidence</h2><div class="table"><table><thead><tr><th>ID</th><th>Finding</th><th>Severity</th><th>Outcome</th><th>Evidence</th></tr></thead><tbody>${rows}</tbody></table></div></section>
<small>Counts describe findings in the stated release and observation window. A mitigation requires evidence. The pre-release count records confirmed QA findings resolved before release. Open defects are excluded from the escape-rate denominator.</small>
</main></body></html>`;
}

if (require.main === module) {
  try {
    const source = process.argv[2] || (process.env.QUALITY_IMPACT_DATA || join(__dirname, 'quality-impact-data.json'));
    const target = process.argv[3] || 'quality-impact.html';
    writeFileSync(target, renderQualityImpact(JSON.parse(readFileSync(source, 'utf8')), { standalone: true }));
    console.log('Report saved to ' + target);
  } catch (error) {
    console.error('Report could not be generated: ' + error.message);
    process.exitCode = 1;
  }
}

module.exports = { renderQualityImpact };
