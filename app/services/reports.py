from io import BytesIO
from html import escape
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from openpyxl import Workbook
def html_report(reviews,runs):
 rows=''.join(f"<tr><td>{escape(str(x['kind']))}</td><td>{escape(str(x['title']))}</td><td>{escape(str(x['status']))}</td><td>{escape(str(x['source']))}</td></tr>" for x in reviews)
 rr=''.join(f"<tr><td>{escape(str(x['agent']))}</td><td>{escape(str(x['title']))}</td><td>{escape(str(x['source']))}</td></tr>" for x in runs)
 return f"<!doctype html><html><head><meta charset='utf-8'><title>Agentic QA Report</title><style>body{{font:14px Arial;margin:35px;color:#182235}}h1{{color:#bd2633}}table{{border-collapse:collapse;width:100%;margin:15px 0}}td,th{{border:1px solid #ddd;padding:8px;text-align:left}}th{{background:#f2f4f7}}</style></head><body><h1>Agentic QA Hub — QA Report</h1><h2>Review queue</h2><table><tr><th>Type</th><th>Item</th><th>Status</th><th>Source</th></tr>{rows}</table><h2>Agent runs</h2><table><tr><th>Agent</th><th>Title</th><th>Source</th></tr>{rr}</table></body></html>"
def pdf_report(reviews,runs):
 b=BytesIO();doc=SimpleDocTemplate(b,pagesize=A4);s=getSampleStyleSheet();story=[Paragraph('Agentic QA Hub — QA Report',s['Title']),Spacer(1,12),Paragraph('Review queue',s['Heading2'])]
 data=[['Type','Item','Status']]+[[x['kind'],x['title'][:50],x['status']] for x in reviews[:100]];t=Table(data,repeatRows=1);t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTSIZE',(0,0),(-1,-1),8)]));story.append(t);doc.build(story);return b.getvalue()
def xlsx_report(reviews,runs):
 w=Workbook();s=w.active;s.title='Review Queue';s.append(['Type','Title','Status','Source','Created'])
 for x in reviews:s.append([x['kind'],x['title'],x['status'],x['source'],x['created_at']])
 r=w.create_sheet('Agent Runs');r.append(['Agent','Title','Source','Created'])
 for x in runs:r.append([x['agent'],x['title'],x['source'],x['created_at']])
 for sheet in w:
  for row in sheet.iter_rows():
   for cell in row:
    if cell.data_type == 'f':cell.data_type = 's'
 b=BytesIO();w.save(b);return b.getvalue()
