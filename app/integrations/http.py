import httpx
class IntegrationError(Exception):pass
async def request(method,url,headers=None,auth=None,params=None,json_body=None):
 try:
  async with httpx.AsyncClient(timeout=35,follow_redirects=False) as c:r=await c.request(method,url,headers=headers,auth=auth,params=params,json=json_body)
 except httpx.HTTPError as e:raise IntegrationError('No se pudo conectar al sistema externo') from e
 if r.status_code>=300:raise IntegrationError(f'Remote API HTTP {r.status_code}')
 if r.status_code==204 or not r.content:return {}
 try:return r.json()
 except ValueError:return {'text':r.text}
