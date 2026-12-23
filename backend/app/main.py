from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, profile, vitals, labs, documents, analytics, reports, admin, alerts

app=FastAPI(title='MedScope API',version='3.0.0',description='Personal health data management API. This system does not diagnose disease or prescribe treatment.')
app.add_middleware(CORSMiddleware,allow_origins=list(settings.cors_origins),allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

@app.get('/api/health',tags=['System'])
def health(): return {'status':'ok','service':'medscope-api','version':'3.0.0'}

for r in [auth.router,profile.router,vitals.router,labs.router,documents.router,analytics.router,reports.router,alerts.router,admin.router]:
    app.include_router(r,prefix='/api')
